import os

from embedder_loader import embedding_model, OpenAIEmbeddings
#######################################################
# RAG for test cases
from langchain.retrievers.document_compressors import EmbeddingsFilter
from langchain.retrievers import ContextualCompressionRetriever
from langchain.schema import Document
from langchain.storage import LocalFileStore
from langchain.embeddings import CacheBackedEmbeddings
from langchain_community.vectorstores import FAISS
def rag_test_code(path_to_summary: str, embedding_model: OpenAIEmbeddings, path_to_cache_storage: str):
        # Never send an unbounded raw test body to the embedding endpoint.
        # (Only the embedding/RAG text is capped; the candidate pool is not.)
        max_embed_chars = int(os.getenv("MAST_EMBED_MAX_CHARS", "12000") or 0)
        summarised_test_cases = []
        with open(path_to_summary, 'r', encoding='utf-8', errors='replace') as file: #"summaries_of_test_cases.txt"
                current_test_case = ""
                for line in file:
                        if '###' in line:
                                text = current_test_case
                                if max_embed_chars > 0:
                                        text = text[:max_embed_chars]
                                summarised_test_cases.append(Document(page_content=text))
                                current_test_case=""
                        else:
                                current_test_case += "\n" + line
        # for caching
        store = LocalFileStore(path_to_cache_storage) 
        cached_embedder = CacheBackedEmbeddings.from_bytes_store(
            embedding_model, store, namespace=embedding_model.model
        )

        # store in vectors
        vector = FAISS.from_documents(summarised_test_cases, cached_embedder) 

        # make into retriever tool
        retriever = vector.as_retriever(
            search_kwargs={"k": int(os.getenv("MAST_RAG_TOP_K", "250"))}
        )

        embeddings_filter = EmbeddingsFilter(
            embeddings=cached_embedder,
            similarity_threshold=float(os.getenv("MAST_RAG_THRESHOLD", "0.5")),
        )
        compression_retriever = ContextualCompressionRetriever(base_compressor=embeddings_filter, base_retriever=retriever)

        return compression_retriever
class RAG_DB:
    def __init__(self, 
                 summary_path: str = "summaries_of_test_cases.txt", 
                 embedding_model=embedding_model, 
                 parent_commit: str = "dummy"):
        self.summary_path = summary_path
        self.embedding_model = embedding_model
        self.parent_commit = parent_commit
        self.cache_path = f"./RAG_Embeddings/{parent_commit}/"
    def retriever_relevant(self):
        #parent_commit="dummy"
        local_retriever_test = rag_test_code(path_to_summary=self.summary_path ,embedding_model=self.embedding_model, path_to_cache_storage=self.cache_path)
        print("[INFO] Retriever built and cached.")
        return local_retriever_test
    

# You can have multiple if needed (e.g., for different commits), but this is the default.
import git
if __name__ == "__main__":
    repository_directory = "" # when running this script alone, otherwise the functions are called from batch_main.py
    git_repo = git.Git(repository_directory)
    parent_commit_id = git_repo.execute(['git', 'rev-parse', 'HEAD'])
    DEFAULT_RETRIEVER = RAG_DB(
        summary_path="summaries_of_test_cases.txt",
        embedding_model=embedding_model,
        parent_commit=parent_commit_id
    ).retrieve_relevant_tests()