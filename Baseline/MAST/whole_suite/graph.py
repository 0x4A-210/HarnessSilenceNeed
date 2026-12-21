import os
import json
import time

from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated, Optional
from agents import PreAnalysisAgent, TestMaintenanceAgent, RAGLocalizationAgent, LLMFusionAgent, CommonOnesAgent
from agents import StaticAnalysisAgent, BM25LexicalAgent, TestContentFetcherAgent, PostCheckAgent
from rag import TestRAG


def _log_postcheck(state, branch: str, test_name, content, result: dict) -> None:
    """Append one post-check verdict with its reason (diagnostic; set MAST_POSTCHECK_LOG to override path, empty to disable)."""
    path = os.getenv("MAST_POSTCHECK_LOG", "logs/postcheck_reasons.jsonl")
    if not path:
        return
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        rec = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "commit_hash": state.get("commit_hash", ""),
            "file": state.get("changed_source_file", ""),
            "method": state.get("changed_source_method", ""),
            "branch": branch,
            "test_name": str(test_name),
            "update": result.get("Update_or_Not"),
            "reason": result.get("post_check_reason", ""),
            "content_type": type(content).__name__,
            "content_chars": len(content) if isinstance(content, str) else len(str(content)),
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + chr(10))
    except Exception:
        pass


# Define state
class AgentState(TypedDict):
    # Input
    user_input: str
    commit_hash: str
    file_content: str
    repo_path: str
    #file_content_git_diff: str
    
    # Pre-analysis & Maintenance
    decision: str
    needs_update: bool
    code_summary: str
    maintenance_reason: str
    changed_source_file: str
    changed_source_class: list[str]
    changed_source_method: list[str]
    maintenance_decision: str
    
    # LLM Localization
    llm_relevant_test_files: list[str]
    llm_relevant_test_classes: list[str]
    llm_relevant_test_methods: list[str]

    # Lexical Analysis
    lexical_analysis_tests: list[str]=[]
    lexical_analysis_result: list[str]=[]

   

    # Static Analysis
    static_analysis_tests: list[str]
    static_relevant_test_files: list[str]
    static_relevant_test_classes: list[str]
    static_relevant_test_methods: list[str]
    
    # Combined Results
    relevant_test_files: list[str]
    relevant_test_classes: list[str]
    relevant_test_methods: list[str]
    
    # Output
    rag_result: Optional[str] = None
    retriever: any
    fusion_result: str
    llm_fusion_changed_methods: list[str]
    fusion_reason: str
    common_methods: list[str]
    weighted_methods: list[str]

    #Post-check
    Update_or_Not: bool
    test_method_content_llm_fusion: str
    test_method_content_common_ones: str
    test_method_content_weighted_ones: str
    post_check_reason: str
    post_analysis: str
    postcheck_methods: str
    postcheck_methods_common_ones: str
    postcheck_methods_weighted_ones: str
    
    

# Define nodes
def pre_analysis_node(state: AgentState):
    # C/C++ front-end: the batch runner already maps the hunk to a file stem
    # (class) and function (method); do not ask the Java prompt to re-extract
    # Java classes/methods.
    if os.getenv("MAST_LANG", "java").lower() == "c":
        return {
            "decision": "test_maintenance",
            "changed_source_class": state.get("changed_source_class", "[]"),
            "changed_source_method": state.get("changed_source_method", "[]"),
        }
    #commit_id = state.get("current_commit", "unknown") <- future proof
    temp_pre_analysis_agent = PreAnalysisAgent()
    # Get decision and extracted entities
    preanalysis_result = temp_pre_analysis_agent.decide(
        user_input=state["user_input"],
        file_content=state["file_content"]
    )
    
    decision = preanalysis_result["decision"]
    changed_class = preanalysis_result["changed_source_class"]
    changed_method = preanalysis_result["changed_source_method"]
    
    default_result = f"Pre-analysis Agent: routed to '{decision}'"
    
    return {
        "decision": decision,
        "changed_source_class": changed_class,
        "changed_source_method": changed_method
    }

def maintenance_node(state: AgentState):
    # Ablation ("no maintenance gate"): always continue to localization and use
    # the hunk itself as the RAG query. Diagnostic only; default behaviour is
    # unchanged.
    if os.getenv("MAST_SKIP_MAINTENANCE", "0") == "1":
        return {
            "needs_update": True,
            "maintenance_reason": "Maintenance gate skipped (ablation).",
            "code_summary": state["user_input"],
            "maintenance_decision": "Test Maintenance Agent: skipped",
        }
    temp_maintenance_agent = TestMaintenanceAgent()
    #analysis = temp_maintenance_agent.analyze(state["user_input"], state["file_content"])
    analysis = temp_maintenance_agent.analyze(state["user_input"])

    needs_update = analysis["needs_update"]
    # Diagnostic only: force the gate open to measure an "oracle gate" (how much
    # recall is lost at this step vs. in localization). Default behaviour is
    # unchanged.
    if os.getenv("MAST_FORCE_GATE", "0") == "1":
        needs_update = True
        summary = (analysis.get("code_summary") or "").strip()
        if not summary or "no update" in summary.lower():
            analysis["code_summary"] = state["user_input"]

    return {
        "needs_update": needs_update,
        "maintenance_reason": analysis["maintenance_reason"],
        "code_summary": analysis["code_summary"],
        "maintenance_decision": f"Test Maintenance Agent: {analysis['maintenance_reason']}"
    }

def RAG_localization_node(state: AgentState):
    # Use code_summary for RAG context
    #rag_results = rag_system.retrieve_relevant_tests(state["code_summary"])
    retriever = state.get("retriever")  # ← Passed from evaluate()
    temp_local_agent = RAGLocalizationAgent(rag_system=retriever)

    ####### RAG input content #######

    rag_results=temp_local_agent.localize(state["code_summary"])

    ##################################

    if not rag_results or len(rag_results) == 0:
        result_text = "No relevant test cases found."
    else:
        #result_text = f"Relevant test cases: {', '.join(rag_results)}"
        result_text = f"Relevant test cases: {(rag_results)}"
    
    return {"rag_result": f"Test Localization Agent: {result_text}"}
###################################
#Static Analysis
def static_analysis_node(state: AgentState):
    agent = StaticAnalysisAgent()
    
    result = agent.analyze(
        commit_hash=state.get("commit_hash", "unknown"),
        changed_source_class=state.get("changed_source_class", "[]"),
        changed_source_method=state.get("changed_source_method", "[]")
    )
    
    return {
        "static_analysis_tests": result["static_analysis_tests"],
        "static_analysis_result": result["static_analysis_result"]
    }

###################################
###################################
#Lexical Analysis
def lexical_analysis_node(state: AgentState):
    """
    Node that performs BM25 lexical retrieval based on code change or summary.
    """
    try:
        agent = BM25LexicalAgent(index_dir=f"./lexical_analysis/bm25_index_{state.get('commit_hash')}")
        
        # Use the most informative query available
        query = state.get("user_input")
        if not query.strip():
            return {
                "lexical_analysis_tests": [],
                "lexical_analysis_result": "Lexical Analysis: No query text available."
            }

        top_tests = agent.retrieve(
            query,
            top_k=int(os.getenv("MAST_BM25_TOP_K", "5")),
            min_score=float(os.getenv("MAST_BM25_MIN_SCORE", "50.0")),
        )
        
        return {
            "lexical_analysis_tests": top_tests,
            "lexical_analysis_result": f"Lexical Analysis (BM25): {len(top_tests)} tests retrieved."
        }
    
    except Exception as e:
        print(f"⚠️ BM25 Lexical Analysis failed: {e}")
        return {
            "lexical_analysis_tests": [],
            "lexical_analysis_result": f"Lexical Analysis failed: {str(e)}"
        }
###################################

###################################

def llm_fusion_node(state: AgentState):
    # Use code_summary for RAG context
    retriever = state.get("retriever")  # ← Passed from evaluate()
    temp_llm_fusion_agent = LLMFusionAgent()
    # Normalize static analysis tests: Class.Method → Method
    static_methods = {
        t.split(".")[-1] for t in state["static_analysis_tests"]
        if isinstance(t, str)
    }
    fusion_results=temp_llm_fusion_agent.fusion(state["rag_result"], static_methods, state['lexical_analysis_tests'])

    return {"llm_fusion_changed_methods":fusion_results["llm_fusion_changed_methods"],"fusion_reason":fusion_results["reasoning"]}
###################################

def common_ones_node(state: AgentState):
    '''
    # Normalize static analysis tests: Class.Method → Method
    static_methods = {
        t.split(".")[-1] for t in state["static_analysis_tests"]
        if isinstance(t, str)
    }
    '''

    temp_common_ones_agent = CommonOnesAgent(state['lexical_analysis_tests'],state["static_analysis_tests"], state["rag_result"])
    common_results=temp_common_ones_agent.compute_groups()

    common_methods=common_results['in_all_3']+common_results['in_any_2']
    
    return {"common_methods":common_methods}

def weighted_ones_node(state: AgentState):

    temp_weighted_ones_agent = CommonOnesAgent(state['lexical_analysis_tests'],state["static_analysis_tests"], state["rag_result"])
    weighted_results=temp_weighted_ones_agent.get_weighted_tests()

    return {"weighted_methods":weighted_results}
###################################

def test_content_fetcher_llm_fusion_node(state: AgentState):

    temp_test_content_fetcher_agent = TestContentFetcherAgent()
    test_content_list=[]
    for i in state["llm_fusion_changed_methods"]:

        test_content=temp_test_content_fetcher_agent.find_method(i,state["repo_path"])
        try:
            temp=test_content['matches'][0]['content']
            test_content_list.append(temp)
        except:
            test_content_list.append("")
    return {"test_method_content_llm_fusion":test_content_list}
###################################

def test_content_fetcher_common_ones_node(state: AgentState):

    temp_test_content_fetcher_common_ones_agent = TestContentFetcherAgent()
    test_content_list=[]
    for i in state["common_methods"]:

        test_content=temp_test_content_fetcher_common_ones_agent.find_method(i,state["repo_path"])

        try:
            temp=test_content['matches'][0]['content']
            test_content_list.append(temp)
        except:
            test_content_list.append("")
    return {"test_method_content_common_ones":test_content_list}
###################################

def test_content_fetcher_weighted_ones_node(state: AgentState):

    temp_test_content_fetcher_weighted_ones_agent = TestContentFetcherAgent()
    test_content_list=[]
    for i in state["weighted_methods"]:
        test_content=temp_test_content_fetcher_weighted_ones_agent.find_method(i,state["repo_path"])
        try:
            #print("only content:",test_content['matches'][0]['content'])
            temp=test_content['matches'][0]['content']
            test_content_list.append(temp)
        except:
            test_content_list.append("")
    return {"test_method_content_weighted_ones":test_content_list}
###################################

def postcheck_llm_fusion_node(state: AgentState):

    temp_post_check_agent = PostCheckAgent()
    postcheck_methods_list=[]
    postcheck_result_list=[]
    for i,j in zip(state["llm_fusion_changed_methods"],state["test_method_content_llm_fusion"]):
        postcheck_result=temp_post_check_agent.decide(state['user_input'],j)
        _log_postcheck(state, "llm_fusion", i, j, postcheck_result)
        if postcheck_result["Update_or_Not"] == "True":
            postcheck_methods_list.append(i)
        postcheck_result_list.append(postcheck_result)
    return {"postcheck_methods":postcheck_methods_list}
###################################

###################################

def postcheck_common_ones_node(state: AgentState):

    temp_post_check_common_ones_agent = PostCheckAgent()
    postcheck_methods_list=[]
    postcheck_result_list=[]
    for i,j in zip(state["common_methods"],state["test_method_content_common_ones"]):
        postcheck_result=temp_post_check_common_ones_agent.decide(state['user_input'],j)
        _log_postcheck(state, "common", i, j, postcheck_result)
        if postcheck_result["Update_or_Not"] == "True":
            postcheck_methods_list.append(i)
        postcheck_result_list.append(postcheck_result)
    return {"postcheck_methods_common_ones":postcheck_methods_list}
###################################

###################################

def postcheck_weighted_ones_node(state: AgentState):

    temp_post_check_weighted_ones_agent = PostCheckAgent()
    postcheck_methods_list=[]
    postcheck_result_list=[]
    for i,j in zip(state["weighted_methods"],state["test_method_content_weighted_ones"]):
        postcheck_result=temp_post_check_weighted_ones_agent.decide(state['user_input'],j)
        _log_postcheck(state, "weighted", i, j, postcheck_result)
        if postcheck_result["Update_or_Not"] == "True":
            postcheck_methods_list.append(i)
        postcheck_result_list.append(postcheck_result)
    return {"postcheck_methods_weighted_ones":postcheck_methods_list}
###################################

# --- New routing function after maintenance ---
def route_after_maintenance(state: AgentState):
    if state["needs_update"]:
        return "start_analysis"
    else:
        return END  # End early if no update needed


# Build graph
workflow = StateGraph(AgentState)

workflow.add_node("pre_analysis", pre_analysis_node)
workflow.add_node("maintenance", maintenance_node)
workflow.add_node("RAG", RAG_localization_node)
# After localization_node, add static_analysis_node
workflow.add_node("lexical_analysis", lexical_analysis_node)
workflow.add_node("static_analysis", static_analysis_node)
workflow.add_node("llm_fusion", llm_fusion_node)
workflow.add_node("common_ones", common_ones_node)
workflow.add_node("weighted_ones", weighted_ones_node)
workflow.add_node("test_content_fetcher_llm_fusion", test_content_fetcher_llm_fusion_node)
workflow.add_node("postcheck_llm_fusion", postcheck_llm_fusion_node)
workflow.add_node("test_content_fetcher_weighted_ones", test_content_fetcher_weighted_ones_node)
workflow.add_node("postcheck_weighted_ones", postcheck_weighted_ones_node)
workflow.add_node("test_content_fetcher_common_ones", test_content_fetcher_common_ones_node)
workflow.add_node("postcheck_common_ones", postcheck_common_ones_node)

workflow.set_entry_point("pre_analysis")

# ➡️ ALWAYS: plan → maintenance (no exceptions)
workflow.add_edge("pre_analysis", "maintenance")

workflow.add_node("start_analysis", lambda state: state)  # passthrough node

# Conditional edge from maintenance
workflow.add_conditional_edges(
    "maintenance",
    route_after_maintenance,
    {
        "start_analysis": "start_analysis",
        END: END,
    }
)

# From start_analysis, fan out to all three analysis paths
workflow.add_edge("start_analysis", "RAG")
workflow.add_edge("start_analysis", "lexical_analysis")
workflow.add_edge("start_analysis", "static_analysis")


workflow.add_edge("RAG", "llm_fusion")

# Then to END
workflow.add_edge("lexical_analysis","llm_fusion")
workflow.add_edge("static_analysis", "llm_fusion")
workflow.add_edge("llm_fusion", "test_content_fetcher_llm_fusion")
workflow.add_edge("test_content_fetcher_llm_fusion", "postcheck_llm_fusion")
workflow.add_edge("postcheck_llm_fusion", END)
#common ones
workflow.add_edge("RAG","common_ones")
workflow.add_edge("lexical_analysis","common_ones")
workflow.add_edge("static_analysis", "common_ones")
workflow.add_edge("common_ones", "test_content_fetcher_common_ones")
workflow.add_edge("test_content_fetcher_common_ones", "postcheck_common_ones")
workflow.add_edge("postcheck_common_ones", END)
#weighted ones
workflow.add_edge("RAG","weighted_ones")
workflow.add_edge("lexical_analysis","weighted_ones")
workflow.add_edge("static_analysis", "weighted_ones")
workflow.add_edge("weighted_ones", "test_content_fetcher_weighted_ones")
workflow.add_edge("test_content_fetcher_weighted_ones", "postcheck_weighted_ones")
workflow.add_edge("postcheck_weighted_ones", END)
app = workflow.compile()

# Rendering the graph through mermaid.ink needs network access. Keep it
# optional so offline runs still start (same graph, unchanged).
if os.getenv("MAST_RENDER_GRAPH", "0") == "1":
    try:
        png_bytes = app.get_graph().draw_mermaid_png()
        with open("graph.png", "wb") as f:
            f.write(png_bytes)
    except Exception as exc:  # pragma: no cover - network dependent
        print(f"⚠️ Could not render graph.png: {exc}")
try:
    app.get_graph().print_ascii()
except Exception:
    pass