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
        summarised_test_cases = []
        with open(path_to_summary, 'r', encoding='utf-8', errors='replace') as file: #"summaries_of_test_cases.txt"
                current_test_case = ""
                for line in file:
                        if '###' in line:
                                summarised_test_cases.append(Document(page_content=current_test_case))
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
        retriever = vector.as_retriever(search_kwargs={'k': 250})

        embeddings_filter = EmbeddingsFilter(embeddings=cached_embedder, similarity_threshold=0.01)
        compression_retriever = ContextualCompressionRetriever(base_compressor=embeddings_filter, base_retriever=retriever)

        return compression_retriever
#######################################################
import statistics
from retriever_builder import RAG_DB
class TestRAG:
    def __init__(self, 
                 summary_path: str = "summaries_of_test_cases.txt", 
                 embedding_model=embedding_model, 
                 parent_commit: str = "dummy"):
        self.summary_path = summary_path
        self.embedding_model = embedding_model
        self.parent_commit = parent_commit
        self.cache_path = f"./cacheEmbeddingTest{parent_commit}/"
        self._retriever = None 

    def _build_retriever(self):
        """Build and cache the retriever"""
        if self._retriever is None:
            print(f"[INFO] Building retriever for commit: {self.parent_commit}")
            self._retriever = rag_test_code(
                path_to_summary=self.summary_path,
                embedding_model=self.embedding_model,
                path_to_cache_storage=self.cache_path
            )
            print(f"[INFO] Retriever built and cached at {self.cache_path}")
        return self._retriever
    def retrieve_relevant_tests(self, query: str):
        retriever = self._build_retriever()
        compressed_docs = retriever.get_relevant_documents(query)
        doc_list = []
        for d in compressed_docs:
            doc_list.append(d.state["query_similarity_score"])

        mean = statistics.mean(doc_list)
        stdev = statistics.stdev(doc_list)
        final_list = []
        for i, d in enumerate(compressed_docs):
            if d.state["query_similarity_score"] > (mean + 0.8416*stdev): 
                final_list.append(d)

        return_content="\n".join([f"{d.page_content}\n" for d in final_list])
        print("here are the return content", return_content)
        return return_content
