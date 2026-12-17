# AIM Explorer IPT Analytics

Instagram Prime Time (IPT) is a small analytics dashboard that studies post-level Instagram Insights data to find the days and hours associated with the highest average reach.

## Features
- Upload an Instagram Insights CSV
- Match publication date/time and reach columns
- Analyze all content types together
- View a weekly day/hour reach heatmap
- Compare average and median reach by time slot
- Apply a minimum post-count threshold
- Download the time-slot results

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install dependencies:

   `pip install -r requirements.txt`

4. Start the app:

   `streamlit run app.py`

## Required data

Use post-level data: one row per Instagram post. At minimum, include:
- Publication date and time
- Reach

Optional columns:
- Impressions
- Content type

Do not use daily account-level reach as if it were post-level reach. Account-level reach may include overlapping audiences across posts.

## Notes
- The timestamp is treated as the account's local publishing time.
- All content types are included in this first version.
- A time slot with few posts is marked as low sample.
- Historical association does not prove posting time caused higher reach.
- Do not upload private follower data or personal information.

## Next steps
- Validate column names against an actual Meta Business Suite export.
- Add a proper data-quality report.
- Add confidence intervals and a test plan for recommended posting windows.
- Consider Meta API integration only after the CSV workflow works.
