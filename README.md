# High School Track & Field State Analytics

An end-to-end data engineering and analytics pipeline that scrapes, stores, and visualizes national high school track & field performance data to identify which states are consistently developing elite athletes over time.

Includes a tkinter script that can be set on your desktop to get a report of scraping using your OS.

---

## Dashboard Walkthrough

🎥 [![Dashboard Walkthrough](readme/loom_thumbnail.png)](https://www.loom.com/share/d5d401140243492facd7419f5ef7db0b)


> The dashboard tracks state-level performance trends across events, years, and genders. Includes a custom improvement metric that accounts for average times, depth of talent, national ranking counts, and year-over-year coefficient changes.

---

## Scale

This pipeline operates across every combination of the following parameters:

| Dimension | Coverage |
|---|---|
| States | All 50 US states |
| Events | 100m, 200m, 400m, 800m, 1600m, 3200m, and field events |
| Years | Multiple seasons |
| Genders | Boys and Girls |
| Athletes per state/event | Up to 250 ranked athletes |

Each combination maps to a unique URL on Milesplit.com, meaning the scraper navigates and extracts data from **thousands of pages per full run.**

---

## Pipeline Overview

```
Milesplit.com (authenticated session)
    → Selenium navigates state × event × year × gender × page URLs
    → pandas reads HTML ranking tables into DataFrames
    → School detail pages scraped for address and city (cached to avoid repeat visits)
    → MySQL stores rankings, school info, and update timestamps
    → PowerBI connects via MySQL connector
    → DAX measures compute state improvement metrics
    → Dashboard visualizes trends year-over-year
```

---

## Database Design

Three tables were designed to support efficient scraping, avoid redundant work, and enable clean analytics in PowerBI:

### `ranktable`
The core dataset. Every athlete ranking entry for every state, event, year, and gender.

| Column | Description |
|---|---|
| Ranking | State rank for that event and year |
| TimeMark | Performance time or field mark |
| Event | Track or field event |
| Name | Athlete name |
| Grade | Graduation year of the athlete |
| School | School or team name |
| State | State abbreviation |
| Gender | Boys or Girls |
| Year | Season year |

*Primary key: (Ranking, TimeMark, Name, Year). Prevents duplicate entries across runs*

### `schooltable`
Stores school location data independently from rankings. Once a school is scraped, it is never visited again. The scraper checks this table before navigating to any school page.

| Column | Description |
|---|---|
| School | School name |
| Address | Street address |
| City | City |
| State | State abbreviation |

*Primary key: (School, State). A school name can exist in multiple states*

### `timetable` — The Staleness Tracker
This table was the key design decision that makes the scraper production-ready. Without it, every run would re-scrape every page regardless of whether the data had changed. Since historical season data never changes, only the current season needs updating.

| Column |Description |
|---|---|
| date_updated | UTC date of last successful scrape |
| gender | Gender dimension |
| state | State dimension |
| year | Season year |
| event | Event dimension |

*Primary key: (gender, state, year, event). One record per unique combination*

Before scraping any combination, the pipeline checks this table. If the last update was less than a week ago, that combination is skipped entirely. If the date is not the same year, the combination is skipped. Saves hours of runtime on repeat executions and avoids unnecessary load on the source site.

---

## Analytics — PowerBI Dashboard

The dashboard was built in PowerBI using custom DAX measures and optimized with DAX Studio. Key metrics and views include:

**State Improvement Metric** — A composite score computed per state per event that factors in:
- Average time of the top 250 athletes
- Gap between the top and bottom ranked athlete (depth indicator)
- Count of nationally ranked athletes
- Year-over-year coefficient change

This metric surfaces states that are not just fast today, but consistently getting faster relative to the national average and to other states.

**Trend Charts** — Year-over-year performance lines for any state and event combination, making it easy to spot programs on the rise or in decline.

**Athlete Info Views** — Individual athlete and school-level breakdowns filterable by state, event, gender, and year.

---

## Project Structure

```
hs_runners/
├── code_files/
│   ├── milesplit.py          # Contains all functions for scraping and main function
│   ├── sql_class.py          # Functions for creating and adding to SQL tables
│   └── startup_script.py     # tkinter script 
├── environment.yml           # Conda environment
└── README.md
```

---

## Setup

### Prerequisites
- Python 3.10
- MySQL 8.0
- Google Chrome + ChromeDriver
- Milesplit.com account (Pro subscription required for full rankings access)
- PowerBI Desktop (for dashboard)

### Installation

```bash
git clone https://github.com/reyrey112/hs_runners.git
cd hs_runners
conda env create -f environment.yml
conda activate hs_runners
```

### Environment Variables

Create a `.env` file in the root directory:

```
MILESPLIT_EMAIL=your-milesplit-email
MILESPLIT_PASSWORD=your-milesplit-password
SERVICE_DRIVER_PATH=your/local/servicedriver/path
MYSQL_HOST=localhost
MYSQL_USER=your-mysql-user
MYSQL_PASSWORD=your-mysql-password
MYSQL_DATABASE=your-database-name
```

### Run

```bash
python milesplit.py
```

The scraper will initialize the database tables if they don't exist, check the timetable for stale combinations, and begin scraping only what needs updating.

---

## Key Engineering Decisions

**Why Selenium over requests/BeautifulSoup?** Milesplit requires authentication and renders some content dynamically. Selenium handles the login flow and JavaScript rendering that a plain HTTP request can't.

**Why cache school pages separately?** School addresses don't change year to year. Storing them in a dedicated table and checking before every visit cuts down thousands of redundant page loads across a full multi-year scrape.

**Why a timetable instead of just re-scraping everything?** Historical season data is immutable. A 2022 ranking won't change. The timetable lets the pipeline behave like an incremental ETL pipeline: Only the current season gets refreshed while everything else doesn't have to be. This reduces a full  scrape runtime from days to a manageable weekly update.

**Why PowerBI over a Python dashboard?** The audience for this analysis is athletes themselves, not engineers. PowerBI's drag-and-drop filtering and shareable reports fit that use case better than a Streamlit or Dash app would.

---

## Outlook

The current pipeline is exploratory and visualization-focused. Natural extensions include:

- [ ] Predictive modeling: Forecasting which states will improve most next season based on current grade distributions
- [ ] Athlete graduation tracking: Using the Grade column to follow cohorts across seasons
- [ ] Automated weekly refresh via cron job or Airflow
- [ ] Cloud migration: Move MySQL to RDS and run scraper on a schedule in AWS Lambda or EC2
