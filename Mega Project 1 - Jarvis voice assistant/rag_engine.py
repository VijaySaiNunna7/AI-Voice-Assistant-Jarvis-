import os
import warnings
import re
import PyPDF2
import shutil
import time
import logging
import sys

# --- LOGGER SETUP ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("jarvis_debug.log", mode='w'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("JARVIS_RAG")

# Silence noisy warnings
warnings.filterwarnings("ignore")
os.environ["USER_AGENT"] = "JarvisVoiceAssistant/1.0"

from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import ChatOllama
from langchain_core.documents import Document

class JARVISRag:
    def __init__(self, model_name="gemma2:2b"):
        self.model_name = model_name
        self.persist_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_faiss_index")
        
        logger.info(f"Initializing RAG with model: {model_name}")
        try:
            self.embeddings = OllamaEmbeddings(model=model_name)
            self.llm = ChatOllama(model=model_name, temperature=0)
            logger.info("Ollama connections established.")
        except Exception as e:
            logger.error(f"Failed to connect to Ollama: {str(e)}")
            
        self.vector_store = None
        self.active_source = None

    def load_pdf(self, file_path):
        """High-speed stable processing using FAISS."""
        try:
            source_name = os.path.basename(file_path)
            logger.info(f"Process starting for PDF: {source_name}")
            
            # Step 1: Read File
            text = ""
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for i, page in enumerate(reader.pages):
                    content = page.extract_text()
                    if content: text += content + "\n"
            
            if not text.strip():
                return False, "PDF is empty."

            # Step 2: Chunking
            logger.info("Splitting text...")
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=120)
            docs = [Document(page_content=text, metadata={"source": source_name})]
            splits = text_splitter.split_documents(docs)
            total = len(splits)
            logger.info(f"Total chunks: {total}")

            # Step 3: Vectorization using FAISS (The "Stable" method)
            logger.info("Starting FAISS Vectorization...")
            
            # Process in small batches to show progress
            batch_size = 10 
            # First Batch to create the store
            self.vector_store = FAISS.from_documents(
                documents=splits[:batch_size],
                embedding=self.embeddings
            )
            logger.info(f"Progress: {batch_size}/{total} chunks finished...")

            # Remaining Batches
            for i in range(batch_size, total, batch_size):
                end_idx = min(i + batch_size, total)
                batch = splits[i:end_idx]
                # FAISS add is extremely stable
                self.vector_store.add_documents(batch)
                logger.info(f"Progress: {end_idx}/{total} chunks finished...")
                time.sleep(0.05) # Tiny pause

            # Save the index to disk for future use
            self.vector_store.save_local(self.persist_dir)
            
            self.active_source = source_name
            logger.info("FAISS Knowledge Base ready.")
            return True, f"I have finished learning from {source_name}. My memory is now rock-solid."
            
        except Exception as e:
            logger.critical(f"RAG Error: {str(e)}", exc_info=True)
            return False, f"Memory Error: {str(e)}"

    def ask(self, query):
        if not self.vector_store:
            # Try to reload from disk
            if os.path.exists(self.persist_dir):
                logger.info("Reloading FAISS index from disk...")
                self.vector_store = FAISS.load_local(self.persist_dir, self.embeddings, allow_dangerous_deserialization=True)
            else:
                return None
        
        try:
            logger.info(f"Searching index for: {query}")
            # Search for the most relevant context
            results = self.vector_store.similarity_search(query, k=4)
            context = "\n\n---\n\n".join([doc.page_content for doc in results])
            
            prompt = f"Using this context, answer accurately: {query}\n\nCONTEXT:\n{context}"
            response = self.llm.invoke(prompt)
            return {"answer": response.content, "source": self.active_source or "Saved Index"}
        except Exception as e:
            logger.error(f"Ask error: {str(e)}")
            return None

    def reset(self):
        self.vector_store = None
        self.active_source = None
        if os.path.exists(self.persist_dir):
            try: shutil.rmtree(self.persist_dir)
            except: pass

if __name__ == "__main__":
    logger.info("FAISS RAG Started Directly.")
