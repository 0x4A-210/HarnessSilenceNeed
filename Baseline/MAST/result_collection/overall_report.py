#!/usr/bin/env python3
"""
Aggregate classification metrics (including F2 score) across all commit folders.
Run this script from the result_collection/ directory.
"""
import pandas as pd
import glob
import os
from pathlib import Path

def calculate_overall_metrics():
    # Find all metric files in subdirectories (e.g., */metrics_*.xlsx)
    metric_files = glob.glob(os.path.join(os.getcwd(), "*", "metrics_*.xlsx"))
    
    if not metric_files:
        raise FileNotFoundError(
            "No metric files found! Ensure you're running this script from result_collection/ "
            "and files exist in subdirectories like result_collection/<commit_id>/metrics_<commit_id>.xlsx"
        )
    
    print(f"✓ Found {len(metric_files)} metric files")
    
    # Aggregate counts per method
    method_counts = {}
    file_sources = {}  # Track which commits contributed to each method
    
    for file_path in sorted(metric_files):
        try:
            df = pd.read_excel(file_path)
            
            # Normalize column names (handle case sensitivity/spaces)
            df.columns = df.columns.str.strip().str.lower()
            
            # Verify required columns
            required = {'method', 'tp', 'fp', 'fn','tn'}
            if not required.issubset(df.columns):
                print(f"⚠ Skipping {Path(file_path).name}: missing columns {required - set(df.columns)}")
                continue
            
            # Process each row
            for _, row in df.iterrows():
                method = str(row['method']).strip()
                if not method or method.lower() == 'nan':
                    continue
                
                tp = int(row['tp']) if pd.notna(row['tp']) else 0
                fp = int(row['fp']) if pd.notna(row['fp']) else 0
                fn = int(row['fn']) if pd.notna(row['fn']) else 0
                tn = int(row['tn']) if pd.notna(row['tn']) else 0
                total = int(row['total']) if pd.notna(row['total']) else 0
                
                if method not in method_counts:
                    method_counts[method] = {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0, 'total':0}
                    file_sources[method] = set()
                
                method_counts[method]['tp'] += tp
                method_counts[method]['fp'] += fp
                method_counts[method]['fn'] += fn
                method_counts[method]['tn'] += tn
                method_counts[method]['total'] += total

                file_sources[method].add(Path(file_path).parent.name)

        except Exception as e:
            print(f"⚠ Error processing {file_path}: {str(e)}")
            continue
     
    if not method_counts:
        raise ValueError("No valid metric data found in any files!")
    
    # Calculate metrics from aggregated counts
    results = []
    for method, counts in sorted(method_counts.items()):
        tp, fp, fn, tn, total = counts['tp'], counts['fp'], counts['fn'], counts['tn'], counts['total']
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        accuracy = (tp+tn) / (tp + tn+ fp+ fn) if (tp + tn+ fp+ fn) > 0 else 0.0
        
        # F1 score (beta=1)
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        # F2 score (beta=2) - emphasizes recall
        beta = 2
        beta_sq = beta ** 2  # 4
        f2 = ((1 + beta_sq) * precision * recall) / (beta_sq * precision + recall) \
             if (beta_sq * precision + recall) > 0 else 0.0
        
        results.append({
            'method': method,
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'tn': tn,
            'total': total,
            'precision': precision,
            'recall': recall,
            'accuracy': accuracy,
            'f1_score': f1,
            'f2_score': f2,
            'source_commits': ', '.join(sorted(file_sources[method]))
        })
    
    # Create results DataFrame
    result_df = pd.DataFrame(results)
    
    # Reorder columns for readability
    result_df = result_df[[
        'method', 'tp', 'fp', 'fn', 'tn','total',
        'precision', 'recall', 'accuracy','f1_score', 'f2_score', 'source_commits'
    ]]
    
    # Sort by F1 score (descending) for easy comparison
    result_df = result_df.sort_values('f1_score', ascending=False).reset_index(drop=True)
    
    # Save to Excel with formatted metrics
    output_path = os.path.join(os.getcwd(), "overall_metrics_summary.xlsx")
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        result_df.to_excel(writer, index=False, sheet_name='Overall Metrics')
        
        # Format percentage columns (precision, recall, f1, f2)
        worksheet = writer.sheets['Overall Metrics']
        for col in ['G', 'H', 'I', 'J', 'K']:  # columns E-H = precision, recall, f1, f2
            for row in range(2, len(result_df) + 2):
                worksheet[f"{col}{row}"].number_format = '0.00%'
    
    # Print console summary
    print("\n" + "="*85)
    print("OVERALL METRICS SUMMARY (aggregated across all commits)")
    print("="*85)
    summary = result_df[['method', 'precision', 'recall', 'accuracy','f1_score', 'f2_score']].copy()
    for col in ['precision', 'recall', 'f1_score', 'f2_score']:
        summary[col] = (summary[col] * 100).round(2).astype(str) + '%'
    print(summary.to_string(index=False))
    print("="*85)
    
    # Count unique commits
    all_commits = set().union(*file_sources.values()) if file_sources else set()
    
    print(f"\n✓ Detailed results saved to: {output_path}")
    print(f"✓ Aggregated data from {len(metric_files)} files across {len(all_commits)} unique commits")
    print("\n💡 Note: F2 score emphasizes recall (β=2). Higher F2 = better recall relative to precision.")
    
    return result_df

if __name__ == "__main__":
    try:
        calculate_overall_metrics()
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)