

# --- Imports ---
import time
import requests
import json
import pandas as pd
from transformers import pipeline
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import matplotlib.pyplot as plt
import io
import pytz
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle

# Jira server details
jira_url = 'https://tracking.i2cinc.com'
jira_access_token = '<YOUR_JIRA_ACCESS_TOKEN>'  # TODO: Set your access token securely, e.g., via environment variable

# JQL query to fetch issues from Jira
jql_query = (
    "project = PO AND Organizations = Belizebank"
)

"""
Load Jira issues from local JSON file instead of API.
"""
with open('d:/BBL Executive Report/jira_data.json', 'r', encoding='utf-8') as f:
    issues = json.load(f)

print("Total Issues Loaded from File:", len(issues))

# Dump all issues into a DataFrame
if issues:
    df = pd.json_normalize(issues)
    print(df.head())  # See all available columns

    # Group by status name
    if 'fields.status.name' in df.columns:
        grouped = df.groupby('fields.status.name').size().reset_index(name='count')
        print("\nGrouped by status name:")
        print(grouped)
    else:
        print("Column 'fields.status.name' not found in DataFrame.")
else:
    print("No issues fetched from Jira.")

# exit()

# print(df.head())
# exit()


# Show Jira IDs for all statuses except 'Resolved'
if 'fields.status.name' in df.columns:
    not_resolved = df[df['fields.status.name'] != 'Resolved']
    print("\nJira IDs for statuses except 'Resolved':")
    for status, group in not_resolved.groupby('fields.status.name'):
        print(f"\nStatus: {status}")
        print(group['key'].tolist())
else:
    print("Column 'fields.status.name' not found in DataFrame.")


# Mapping of Jira API values to customer satisfaction ratings
rating_mapping = {
    "com.atlassian.servicedesk.internal.api.customfields.feedback.RequestFeedbackCFValue@d29c0": 1,
    "com.atlassian.servicedesk.internal.api.customfields.feedback.RequestFeedbackCFValue@d2f19": 2,
    "com.atlassian.servicedesk.internal.api.customfields.feedback.RequestFeedbackCFValue@d3472": 3,
    "com.atlassian.servicedesk.internal.api.customfields.feedback.RequestFeedbackCFValue@d39cb": 4,
    "com.atlassian.servicedesk.internal.api.customfields.feedback.RequestFeedbackCFValue@d3f24": 5
}





def fetch_jira_comments(jira_url, issue_key, jira_access_token):
    api_url = f"{jira_url}/rest/api/2/issue/{issue_key}/comment"
    headers = {
        "Authorization": f"Bearer {jira_access_token}",
        "Content-Type": "application/json"
    }
    response = requests.get(api_url, headers=headers)
    if response.status_code == 200:
        return response.json().get('comments', [])
    else:
        print(f"Failed to fetch comments for {issue_key}: {response.status_code}")
        return []

# # Load sentiment analysis pipeline (DistilBERT fine-tuned on SST-2)
# sentiment_analyzer = pipeline("sentiment-analysis")


# def analyze_comment_sentiment(comment_text):
#     try:
#         result = sentiment_analyzer(comment_text[:512])[0]  # Truncate to 512 tokens for BERT
#         return f"Sentiment: {result['label']} (score: {result['score']:.2f})"
#     except Exception as e:
#         return f"[Sentiment analysis failed: {e}]"



# # --- Analyze Comments on Open Jiras (Hugging Face, clean version) ---
# if 'issues' in locals() and issues:
#     df = pd.json_normalize(issues)
#     if 'fields.status.name' in df.columns:
#         open_statuses = [
#             'Waiting for Support',
#             'In Progress',
#             'Pending with Client',
#             'Pending with Internal team',
#             'Pending Network'
#         ]
#         open_jiras = df[df['fields.status.name'].isin(open_statuses)]['key'].tolist()
#         open_jira_comment_analysis = {}
#         for issue_key in open_jiras:
#             comments = fetch_jira_comments(jira_url, issue_key, jira_access_token)
#             analysis_results = []
#             for comment in comments:
#                 text = comment.get('body', '')
#                 if text.strip():
#                     sentiment = analyze_comment_sentiment(text)
#                     analysis_results.append({
#                         'author': comment.get('author', {}).get('displayName', 'Unknown'),
#                         'created': comment.get('created', ''),
#                         'body': text,
#                         'sentiment': sentiment
#                     })
#                     time.sleep(0.5)  # To avoid overloading local resources
#             open_jira_comment_analysis[issue_key] = analysis_results
#         # --- Save analysis to JSON file ---
#         with open("D:/BBL Executive Report/open_jira_comment_analysis.json", "w", encoding="utf-8") as f:
#             json.dump(open_jira_comment_analysis, f, indent=2, ensure_ascii=False)
#         print("Open Jira comment analysis saved to D:/BBL Executive Report/open_jira_comment_analysis.json")





# --- CSAT Score Calculation using DataFrame ---
# Add a column to df for mapped CSAT score
if 'fields.customfield_14505' in df.columns:
    df['csat_score'] = df['fields.customfield_14505'].map(rating_mapping)
    # csat_provided = df['csat_score'].notnull().sum()
    # csat_avg = df.loc[df['csat_score'].notnull(), 'csat_score'].mean()
    # print(f"\nCSAT Provided for {csat_provided} Jiras. Average CSAT: {csat_avg:.2f}")
else:
    print("CSAT field not found in DataFrame.")


# Find highest CSAT score and its corresponding Jira
if 'csat_score' in df.columns:
    max_csat = df['csat_score'].max()
    max_csat_rows = df[df['csat_score'] == max_csat]
    
    min_csat = df['csat_score'].min()
    min_csat_rows = df[df['csat_score'] == min_csat]
    
    print(f"\nHighest CSAT Score: {max_csat}")
    print("Corresponding Jira IDs:", max_csat_rows['key'].tolist())

    print(f"\nLowest CSAT Score: {min_csat}")
    print("Corresponding Jira IDs:", min_csat_rows['key'].tolist())
    
    #Average
    csat_provided = df['csat_score'].notnull().sum()
    csat_avg = df.loc[df['csat_score'].notnull(), 'csat_score'].mean()
    print(f"\nCSAT Provided for {csat_provided} Jiras. Average CSAT: {csat_avg:.2f}")
else:
    print("CSAT score column not found in DataFrame.")

# --- Problem Area and Severity Counts ---
if 'fields.priority.name' in df.columns:
    priority_counts = df['fields.priority.name'].value_counts().to_dict()
    print("Priority-wise Jira count:", priority_counts)
else:
    print("Priority field not found in DataFrame.")



# --- Graphical Representation & Word Document Generation ---
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os


# --- FAST CSV EXPORT: Month-wise CSAT score average, CSAT count, and Jira count ---
if 'fields.created' in df.columns:
    df['created_dt'] = pd.to_datetime(df['fields.created'], utc=True)
    start_date = pd.Timestamp('2025-02-01', tz='UTC')
    end_date = pd.Timestamp('2026-01-31', tz='UTC')
    df['month'] = df['created_dt'].dt.to_period('M')
    # Month-wise Jira count
    jira_monthly = df[(df['created_dt'] >= start_date) & (df['created_dt'] <= end_date)].groupby('month').size().reindex(
        pd.period_range('2025-02', '2026-01', freq='M'), fill_value=0
    )
    # Month-wise CSAT score average and count
    if 'csat_score' in df.columns:
        csat_monthly = df[(df['created_dt'] >= start_date) & (df['created_dt'] <= end_date)].groupby('month')['csat_score'].mean().reindex(
            pd.period_range('2025-02', '2026-01', freq='M'), fill_value=float('nan')
        )
        csat_count_monthly = df[(df['created_dt'] >= start_date) & (df['created_dt'] <= end_date) & (df['csat_score'].notnull())].groupby('month').size().reindex(
            pd.period_range('2025-02', '2026-01', freq='M'), fill_value=0
        )
    else:
        csat_monthly = pd.Series([float('nan')]*12, index=pd.period_range('2025-02', '2026-01', freq='M'))
        csat_count_monthly = pd.Series([0]*12, index=pd.period_range('2025-02', '2026-01', freq='M'))
    # Build DataFrame for export
    export_df = pd.DataFrame({
        'Month': [period.strftime('%b %Y') for period in jira_monthly.index],
        'Jira_Count': jira_monthly.values,
        'CSAT_Avg': csat_monthly.values,
        'CSAT_Count': csat_count_monthly.values
    })
    export_df.to_csv('D:/BBL Executive Report/monthly_jira_csat_data.csv', index=False)
    print('CSV file generated: D:/BBL Executive Report/monthly_jira_csat_data.csv')
else:
    print('Required columns not found in DataFrame.')


