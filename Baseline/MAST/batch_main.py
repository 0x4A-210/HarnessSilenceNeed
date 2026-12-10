import os
from graph import app
#from graph2 import app2
import openpyxl
import git
from test_summarizer import find_test_cases,find_and_summarise_test_cases
from retriever_builder import RAG_DB
from static_analysis.tree import generate_call_graph, is_c_test_path
from lexical_analysis.build_bm25_index import parse_tests_from_file, build_bm25_index 
import sys
from pathlib import Path

repository_directory = os.getenv("MAST_REPO_DIR", "/path/to/target/repo")  # target repository path
module_path = os.getenv("MAST_MODULE_PATH", "")  # module name, empty for single-module repos
glob_pattern_test = os.getenv("MAST_TEST_GLOB", "src/test/**/*.java")
def evaluate(
    path: str,
    input_column: int,
    input_column_commit: int,
    output_column_RAG: int,
    output_column_callgraph: int,
    output_column_BM25: int,
    output_column_fusion: int,
    output_column_common: int,
    output_column_weighted: int,
    output_column_postcheck: int,
    output_column_postcheck_weighted_ones: int,
    output_column_postcheck_common_ones: int,
    test_cases_amount_column:int,
    source_file_column: int = 3,
    source_class_column: int = 4,
    source_method_column: int = 5,
    starting_row: int = 2,
    end_row: int | None = None,   # 👈 dual-mode control
):
    """Evaluates the models."""

    workbook = openpyxl.load_workbook(path)
    sheet = workbook.active
    git_repo = git.Git(repository_directory)

    tmp_string = ""
    entry_number = 1
    parent_commit = None
    test_cases_amount = None

    i = starting_row
    while True:
        # 🛑 Manual stop (testing mode)
        if end_row is not None and i > end_row:
            print(f"🛑 Reached manual end_row={end_row}. Stopping.")
            break
        #print("col num is:",test_cases_amount_column)

        #workbook.save(path)

        # 🛑 Automatic stop (production mode)
        commit_cell = sheet.cell(row=i, column=input_column_commit)
        commit_value = commit_cell.value

        if commit_value is None:
            print(f"🛑 Reached empty commit cell at row {i}. Stopping.")
            break
        git_repo.execute(["git", "checkout", f"{commit_value}~1"])
        print('#' * 20)
        print("processing excel at row:", i)
        print("commit value is:", commit_value)

        # ➕ Source info
        file_value = sheet.cell(row=i, column=source_file_column).value
        print("file path is:", file_value)

        lang = os.getenv("MAST_LANG", "java").lower()
        fval = (file_value or "").replace("\\", "/")
        if lang == "c":
            if not fval.lower().endswith((".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx")):
                print("skipping non C/C++ file")
                i += 1
                continue
            if is_c_test_path(fval):
                print("skipping C/C++ test/harness file rows")
                i += 1
                continue
        else:
            if not fval.lower().endswith(".java"):
                print("skipping non-Java file")
                i += 1
                continue
            if fval and fval.lower().startswith("src/test/"):
                print("skipping test Java file rows")
                i += 1
                continue

        source_class = sheet.cell(row=i, column=source_class_column).value
        source_method = sheet.cell(row=i, column=source_method_column).value
        source_file = file_value

        full_file_path = os.path.join(repository_directory, source_file)

        try:
            with open(full_file_path, "r", encoding="utf-8") as f:
                file_content = f.read()
            print(f"✅ Read {len(file_content)} chars from {source_file}")
        except Exception as e:
            print(f"⚠️ Could not read file {full_file_path}: {e}")
            i += 1
            continue

        # 🔁 New commit handling
        if tmp_string != commit_value:
            git_repo.execute(["git", "checkout", f"{commit_value}~1"])
            parent_commit = git_repo.execute(["git", "rev-parse", "HEAD"])
            _, test_cases_amount=find_test_cases(
                Path(repository_directory)/module_path,
                glob_pattern_test
            )
            print("amount of test cases are:", test_cases_amount)
            sheet.cell(row=i, column=test_cases_amount_column).value = test_cases_amount

            find_and_summarise_test_cases(
                Path(repository_directory)/module_path,
                glob_pattern_test,
                parent_commit,
            )

            test_rag = RAG_DB(
                summary_path=f"Test_Summaries/summaries_of_test_cases_{parent_commit}.txt",
                parent_commit=parent_commit,
            )
            current_retriever = test_rag.retriever_relevant()

            generate_call_graph(repo_path=repository_directory, module_path=module_path)
            
            test_corpus = parse_tests_from_file("tests_tmp.txt")

            build_bm25_index(test_corpus, repository_directory)

            tmp_string = commit_value
            entry_number += 1

        # ➕ Model invocation
        code_input = sheet.cell(row=i, column=input_column).value

        inputs = {
            "user_input": code_input,
            "repo_path":repository_directory,
            "changed_source_file": source_file,
            "file_content": file_content,
            "changed_source_class": source_class,
            "changed_source_method": source_method,
            "retriever": current_retriever,
            "commit_hash": parent_commit,
        }


        response = app.invoke(inputs)
        if response["needs_update"] is False:
            sheet.cell(row=i, column=output_column_RAG).value = response["maintenance_decision"]
            #workbook.save(path)
            i += 1
            continue

        # ✍️ Write outputs
        sheet.cell(row=i, column=output_column_RAG).value = response["rag_result"]
        sheet.cell(row=i, column=output_column_callgraph).value = str(response["static_analysis_tests"])
        sheet.cell(row=i, column=output_column_BM25).value = str(response["lexical_analysis_tests"])
        sheet.cell(row=i, column=output_column_fusion).value = str(response["llm_fusion_changed_methods"])
        sheet.cell(row=i, column=output_column_common).value = str(response["common_methods"])
        sheet.cell(row=i, column=output_column_weighted).value = str(response["weighted_methods"])
        sheet.cell(row=i, column=output_column_postcheck).value = str(response["postcheck_methods"])
        sheet.cell(row=i, column=output_column_postcheck_common_ones).value = str(
            response["postcheck_methods_common_ones"]
        )
        sheet.cell(row=i, column=output_column_postcheck_weighted_ones).value = str(
            response["postcheck_methods_weighted_ones"]
        )
        #workbook.save(path)
        i += 1
    workbook.save(path)
if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Usage: python3 batch_main.py <excel_path>")
        sys.exit(1)

    path = sys.argv[1]
    print("excel path is:",path)
    # set the columns we read the input from and store the output in
    # note: not zero indexed, starts at 1
    input_column = 6 # the column that contains the git diff msg
    input_column_commit = 2
    output_column_RAG = 7
    output_column_callgraph = 8
    output_column_BM25 = 9
    output_column_fusion = 10
    output_column_common = 12
    output_column_weighted = 13
    output_column_postcheck = 14
    output_column_postcheck_common_ones = 15
    output_column_postcheck_weighted_ones = 16
    test_cases_amount_column = 17

    source_file_column = 3   # Column C = 3
    source_class_column = 4  # Column D = 4
    source_method_column = 5 # Column E = 5

    starting_row = 2
    # Setting it to None runs over all rows that have content; MAST_END_ROW is a
    # smoke-test knob (e.g. 2 = only the first data row).
    end_row = int(os.getenv("MAST_END_ROW")) if os.getenv("MAST_END_ROW") else None

    evaluate(
        path=path,
        input_column=input_column,
        input_column_commit=input_column_commit,
        output_column_RAG = 7,
        output_column_callgraph = 8,
        output_column_BM25 = 9,
        output_column_fusion = 10,
        output_column_common = 12,
        output_column_weighted = 13,
        output_column_postcheck = 14,
        output_column_postcheck_common_ones = 15,
        output_column_postcheck_weighted_ones = 16,
        test_cases_amount_column = 17,
        source_file_column=source_file_column,
        source_class_column=source_class_column,
        source_method_column=source_method_column,
        starting_row=starting_row,
        end_row=end_row
    )