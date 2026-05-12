from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.common.exceptions import InvalidArgumentException
import time
import pandas as pd
import numpy as np
import math
from importlib import reload
from datetime import datetime, timezone, timedelta
from tqdm import tqdm
from io import StringIO
from selenium.webdriver.chrome.service import Service
from dotenv import load_dotenv
import os

load_dotenv()

service_object = Service(os.environ.get("SERVICE_DRIVER_PATH"))

import sql_class

reload(sql_class)
import sql_class
from sql_class import sql_helper

sql = sql_helper()

sql.create_schooltable()
sql.create_timetable()
sql.create_ranktable()


def today_date():
    date_time = datetime.now(timezone.utc)
    date = date_time.date()
    return date


def check_day(cursor, day1, gender, state, year, event):

    cursor.execute(
        f"""
            SELECT date_updated FROM timetable WHERE
            gender = {object_to_sql_object(gender)} AND
            state = {object_to_sql_object(state)} AND
            year = {object_to_sql_object(year)} AND
            event = {object_to_sql_object(event)}
        """
    )
    str_day2 = str(sql.cursor.fetchall())[3:-4]
    try:
        day2 = datetime.strptime(str_day2, "%Y-%m-%d").date()
    except ValueError as err:
        return False

    week_diff = timedelta(weeks=1)
    day_diff = day1 - day2

    table_year = str(day1.year)

    if year != table_year:
        return True

    if day_diff < week_diff:
        return True
    else:
        return False


def in_m_to_feet(mark):
    mark_str = str(mark)

    if "m" and "-" in mark:
        x = mark_str.split(" ")[0]
        y = x.split("-")
        ft = float(y[1]) / 12
        new_mark = round(int(y[0]) + ft, 2)
        return new_mark

    elif "m" in mark:
        new_mark_str = mark_str[:-1]
        new_mark = float(new_mark_str) * 3.28084
        return new_mark

    y = mark_str.split("-")
    ft = float(y[1]) / 12
    new_mark = round(int(y[0]) + ft, 2)
    return new_mark


def time_to_seconds(time):
    time_str = str(time)
    y = time_str.split(":")
    if len(y) == 1:
        return time
    else:
        sec = float(y[0]) * 60
        new_time = float(y[1]) + sec
        return new_time


def object_to_sql_object(object):
    if object == None:
        sql_object = str(["N/A"])[1:-1]
        return sql_object
    else:
        sql_object = str([object])[1:-1]
        return sql_object


def float_to_sql_object(object):
    if math.isnan(object):
        sql_object = str([0])[1:-1]
        return sql_object
    else:
        int_object = int(object)
        sql_object = str([int_object])[1:-1]
        return sql_object


def SQL_school_list(cursor, state):
    cursor.execute(f"SELECT School FROM schooltable WHERE State = '{state}'")
    sql_state_school_list = sql.cursor.fetchall()

    state_school_list = [str(school)[2:-3] for school in sql_state_school_list]
    return state_school_list


def move_sql_city(cursor, school, state):
    cursor.execute(
        f"""
            SELECT City FROM schooltable WHERE
            School = {object_to_sql_object(school)} AND
            State = {object_to_sql_object(state)}
        """
    )

    new_city = str(cursor.fetchall())[3:-4]

    return new_city


def move_sql_address(cursor, school, state):
    cursor.execute(
        f"""
            SELECT Address FROM schooltable WHERE
            School = {object_to_sql_object(school)} AND
            State = {object_to_sql_object(state)}
        """
    )

    new_address = str(cursor.fetchall())[3:-4]

    return new_address


def scrape_state_page(
    df, state, gender, event, driver, cursor, state_school_list, ranking_url, year
):

    if "Wind" in df:
        df = df.drop(["Wind", "Athlete/Team", "Meet  Date  Place"], axis=1)
    else:
        df = df.drop(["Athlete/Team", "Meet  Date  Place"], axis=1)

    rows, columns = df.shape
    table_size = range(rows)

    name_list = driver.find_elements(By.CLASS_NAME, "athlete")
    athlete_names = list(table_size)
    for a, name in enumerate(name_list):
        athlete_names[a] = (
            name.get_attribute("innerHTML").split("\n")[2].split("<")[0].strip()
        )

    school_list = driver.find_elements(By.CLASS_NAME, "team")
    schools = list(table_size)
    for b, name in enumerate(school_list):
        schools[b] = (
            name.get_attribute("innerHTML").split("\n")[2].split("<")[0].strip()
        )

    addresses = [None] * rows
    cities = [None] * rows

    for c, name in enumerate(school_list):

        if schools[c] in state_school_list:
            addresses[c] = move_sql_address(cursor, schools[c], state)
            cities[c] = move_sql_city(cursor, schools[c], state)
            continue
        state_school_list.append(schools[c])

        driver.get(ranking_url)
        time.sleep(3)

        school_url = name.get_attribute("innerHTML").split('"')[1::2][0]
        try:
            driver.get(school_url)  # timeout exception occured
        except InvalidArgumentException as err:
            print(err)
            schools[c] = f"Unattached - {state}"
            addresses[c] = "N/A"
            cities[c] = " "
            continue

        time.sleep(3)

        elements = driver.find_elements(By.CLASS_NAME, "align-horizontal")[:2]
        for e in elements:
            str_element = e.get_attribute("innerHTML")
            if "," in str_element:
                cities[c] = str_element.split(">")[1].split(",")[0]
            elif "span" in str_element and "," not in str_element:
                addresses[c] = str_element.split(">")[1].split("<")[0]

    if event in ["D", "J", "S", "HJ", "TJ", "LJ", "PV"]:
        df["Mark"] = df["Mark"].apply(in_m_to_feet)
        df["Mark"] = df["Mark"].apply(object_to_sql_object)

    if event in [
        "100m",
        "200m",
        "400m",
        "800m",
        "1600m",
        "3200m",
        "100H",
        "110H",
        "300H",
        "400H",
    ]:
        df["Time"] = df["Time"].apply(time_to_seconds)
        df["Time"] = df["Time"].apply(object_to_sql_object)

    event_coloumn = [event] * rows
    df.insert(2, "Event", event_coloumn)
    df.insert(3, "Name", athlete_names)
    df.insert(5, "School", schools)
    state_coloumn = [state] * rows
    df.insert(6, "State", state_coloumn)
    df.insert(7, "Address", addresses)
    df.insert(8, "City", cities)
    gender_coloumn = [gender] * rows
    df.insert(9, "Gender", gender_coloumn)
    year_coloumn = [year] * rows
    df.insert(10, "Year", year_coloumn)

    df["Rank"] = df["Rank"].apply(object_to_sql_object)
    df["Grade"] = df["Grade"].apply(float_to_sql_object)

    df["Event"] = df["Event"].apply(object_to_sql_object)
    df["Name"] = df["Name"].apply(object_to_sql_object)
    df["School"] = df["School"].apply(object_to_sql_object)
    df["State"] = df["State"].apply(object_to_sql_object)
    df["Address"] = df["Address"].apply(object_to_sql_object)
    df["City"] = df["City"].apply(object_to_sql_object)
    df["Gender"] = df["Gender"].apply(object_to_sql_object)
    df["Year"] = df["Year"].apply(object_to_sql_object)

    return df, table_size

    # def scrape_nat_page(df, gender, event, driver, cursor):
    if "Wind" in df:
        df = df.drop(["Wind", "Athlete/Team", "Meet  Date  Place"], axis=1)
    else:
        df = df.drop(["Athlete/Team", "Meet  Date  Place"], axis=1)

    name_list = driver.find_elements(By.CLASS_NAME, "athlete")
    athlete_names = list(range(len(name_list)))
    for a, name in enumerate(name_list):
        athlete_names[a] = (
            name.get_attribute("innerHTML").split("\n")[2].split("<")[0].strip()
        )

    state_list = driver.find_elements(By.CLASS_NAME, "state")
    state_names = list(range(len(state_list)))

    for b, nam in enumerate(state_list):
        state_names[a] = nam.get_attribute("innerHTML")

    rows, columns = df.shape
    size = range(rows)

    schools = list(size)

    for b in size:
        schools[b] = (
            driver.find_elements(By.CLASS_NAME, "team")[b]
            .get_attribute("innerHTML")
            .split("\n")[2]
            .split("<")[0]
            .strip()
        )

    addresses = [None] * rows
    cities = [None] * rows

    for c in size:

        if schools[c] in state_school_list:
            addresses[c] = move_sql_address(cursor, schools[c], state)
            cities[c] = move_sql_city(cursor, schools[c], state)
            continue

        driver.get(ranking_url)

        state_school_list.append(schools[c])
        time.sleep(3)
        school_url = (
            driver.find_elements(By.CLASS_NAME, "team")[c]
            .get_attribute("innerHTML")
            .split('"')[1::2][0]
        )

        driver.get(school_url)
        time.sleep(3)

        elements = driver.find_elements(By.CLASS_NAME, "align-horizontal")[:2]

        for e in elements:
            str_element = e.get_attribute("innerHTML")
            if "," in str_element:
                cities[c] = str_element.split(">")[1].split(",")[0]
            elif "span" in str_element and "," not in str_element:
                addresses[c] = str_element.split(">")[1].split("<")[0]

    if event in ["D", "J", "S", "HJ", "TJ", "LJ", "PV"]:
        df["Mark"] = df["Mark"].apply(in_m_to_feet)
        df["Mark"] = df["Mark"].apply(object_to_sql_object)

    if event in [
        "100m",
        "200m",
        "400m",
        "800m",
        "1600m",
        "3200m",
        "100H",
        "110H",
        "300H",
        "400H",
    ]:
        df["Time"] = df["Time"].apply(time_to_seconds)
        df["Time"] = df["Time"].apply(object_to_sql_object)

    event_coloumn = [event] * rows
    df.insert(2, "Event", event_coloumn)
    df.insert(3, "Name", athlete_names)
    df.insert(5, "School", schools)
    state_coloumn = [state] * rows
    df.insert(6, "State", state_coloumn)
    df.insert(7, "Address", addresses)
    df.insert(8, "City", cities)
    gender_coloumn = [gender] * rows
    df.insert(9, "Gender", gender_coloumn)

    df["Rank"] = df["Rank"].apply(object_to_sql_object)
    df["Grade"] = df["Grade"].apply(float_to_sql_object)

    df["Event"] = df["Event"].apply(object_to_sql_object)
    df["Name"] = df["Name"].apply(object_to_sql_object)
    df["School"] = df["School"].apply(object_to_sql_object)
    df["State"] = df["State"].apply(object_to_sql_object)
    df["Address"] = df["Address"].apply(object_to_sql_object)
    df["City"] = df["City"].apply(object_to_sql_object)
    df["Gender"] = df["Gender"].apply(object_to_sql_object)
    pass
    # return df, size


# varibales/parameters for collecting the dataa

states = [
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
]
genders = ["boys", "girls"]
events = [
    "100m",
    "200m",
    "400m",
    "800m",
    "1600m",
    "3200m",
    "100H",
    "110H",
    "300H",
    "400H",
    "D",
    "J",
    "S",
    "HJ",
    "TJ",
    "LJ",
    "PV",
]
years = ["2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016"]
# pages = ["1", "2", "3", "4", "5"]


# state = 'CA'
# gender = 'boys'
# event = 'LJ'
# year = '2025'
# pg = '2'
# i = 1

# log in script


def main(i_states = states, i_genders = genders, i_events = events, i_years = years, i_pages=5):
    states = [i_states]
    genders = [i_genders]
    events = [i_events]
    years = [i_years]
    pages = list()
    for i in range(i_pages):
        pages.append(i + 1)

    options = webdriver.ChromeOptions()
    options.add_argument("--ignore-certificate-errors")
    options.add_argument("--ignore-ssl-errors")
    driver = webdriver.Chrome(service=service_object, options=options)
    driver.implicitly_wait(10)
    driver.get("https://www.milesplit.com/login")

    email = driver.find_element(By.ID, "email")
    password = driver.find_element(By.ID, "password")

    email.send_keys(os.environ.get("MILESPLIT_EMAIL"))
    password.send_keys(os.environ.get("MILESPLIT_PASSWORD"))

    # time.sleep(3)
    driver.find_element(By.ID, "frmSubmit").click()
    time.sleep(3)

    for year in years:

        for gender in genders:
            for state in states:
                state_school_list = SQL_school_list(sql.cursor, state)

                for event in events:
                    date = today_date()

                    if check_day(sql.cursor, date, gender, state, year, event):
                        continue
                    if gender == "boys" and event == "100H":
                        continue
                    if gender == "girls" and event == "110H":
                        continue
                    # if state in ["FL", "IA", "MA", "NJ", "NY", "SC"] and event == "300H":
                    #     continue
                    # if (
                    #     state not in ["FL", "IA", "MA", "NJ", "NY", "SC"]
                    #     and event == "400H"
                    # ):
                    #     continue
                    # if state in ["AK", "HI"] and event == "PV":
                    #     continue

                    for pg in tqdm(pages):
                        # if state == "Nat":
                        #     ranking_url = f"https://milesplit.com/rankings/events/high-school-{gender}/outdoor-track-and-field/{event}?year={year}&page={pg}"
                        # else:
                        ranking_url = f"https://{state}.milesplit.com/rankings/events/high-school-{gender}/outdoor-track-and-field/{event}?year={year}&page={pg}"
                        time.sleep(3)
                        driver.get(ranking_url)
                        time.sleep(3)
                        page = driver.page_source

                        try:
                            df = pd.read_html(StringIO(page))[0]
                        except ValueError as err:
                            if "No tables found" in str(err):
                                break
                            else:
                                raise ValueError(str(err))

                        # if state == "Nat":
                        #     df, size = scrape_nat_page()
                        # else:
                        df, page_size = scrape_state_page(
                            df,
                            state,
                            gender,
                            event,
                            driver,
                            sql.cursor,
                            state_school_list,
                            ranking_url,
                            year,
                        )

                        for s in page_size:
                            ranking = df.loc[s].iloc[0]
                            timemark = df.loc[s].iloc[1]
                            sql_event = df.loc[s].iloc[2]
                            name = df.loc[s].iloc[3]
                            grade = df.loc[s].iloc[4]
                            school = df.loc[s].iloc[5]
                            sql_state = df.loc[s].iloc[6]
                            address = df.loc[s].iloc[7]
                            city = df.loc[s].iloc[8]
                            sql_gender = df.loc[s].iloc[9]
                            sql_year = df.loc[s].iloc[10]

                            sql.add_to_schooltable(school, address, city, sql_state)

                            if s == 0 and pg == "1":
                                sql.remove_query(
                                    sql_year, sql_event, sql_state, sql_gender
                                )

                            sql.add_to_ranktable(
                                sql_year,
                                ranking,
                                timemark,
                                sql_event,
                                name,
                                grade,
                                school,
                                sql_state,
                                sql_gender,
                            )

                    sql.add_to_timetable(
                        object_to_sql_object(str(date)),
                        object_to_sql_object(gender),
                        object_to_sql_object(state),
                        object_to_sql_object(year),
                        object_to_sql_object(event),
                    )
    driver.quit()

if __name__ == "__main__":
    main()

# series = df.loc[0]
# y = str(x.iloc[8])
# rank_query = f"""
#                 INSERT INTO ranktable(Rank, TimeMark, Event, Name, Grade, School, State) VALUES ({series.iloc[0]},{series.iloc[1]},{series.iloc[2]},{series.iloc[3]},{series.iloc[4]},{series.iloc[5]},{series.iloc[6]})
#             """
# sql.cursor.execute(rank_query)

# ranking_url = f"https://{states[0]}.milesplit.com/rankings/events/high-school-{genders[0]}/outdoor-track-and-field/800m?year={years[0]}"
# driver.get(ranking_url)
# time.sleep(3)
# page = driver.page_source
# try:
#     df = pd.read_html(page)[0].drop(["Wind", "Athlete/Team"], axis=1)
# except KeyError as err:
#     df = pd.read_html(page)[0].drop(["Athlete/Team"], axis=1)

# df["new"] = df["Time"]
# df.dtypes

# x = df.iloc[1]
# str(x.iloc[1])

# name_list = driver.find_elements(By.CLASS_NAME, "athlete")
# athlete_names = list(range(len(name_list)))
# for i, name in enumerate(name_list):
#     athlete_names[i] = (
#         name.get_attribute("innerHTML").split("\n")[2].split("<")[0].strip()
#     )

# rows, columns = df.shape
# size = range(rows)

# schools = list(size)
# for i in size:
#     schools[i] = (
#         driver.find_elements(By.CLASS_NAME, "team")[i]
#         .get_attribute("innerHTML")
#         .split("\n")[2]
#         .split("<")[0]
#         .strip()
#     )

# addresses = [None] * rows
# cities = [None] * rows
# for i in size:
#     driver.get(ranking_url)
#     time.sleep(3)
#     school_url = (
#         driver.find_elements(By.CLASS_NAME, "team")[i]
#         .get_attribute("innerHTML")
#         .split('"')[1::2][0]
#     )
#     driver.get(school_url)
#     time.sleep(3)

#     elements = driver.find_elements(By.CLASS_NAME, "align-horizontal")[:2]

#     for e in elements:
#         str_element = e.get_attribute("innerHTML")
#         if "," in str_element:
#             cities[i] = str_element.split(">")[1].split(",")[0]
#         elif "span" in str_element and "," not in str_element:
#             addresses[i] = str_element.split(">")[1].split("<")[0]

# df.insert(2, "Name", athlete_names)
# df.insert(3, "School", schools)
# df.insert(4, "Address", addresses)
# df.insert(5, "City", cities)

# ranking_url = f"https://{state}.milesplit.com/rankings/events/high-school-{gender}/outdoor-track-and-field/{event}?year={year}&page={pg}"
# driver.get(ranking_url)
# time.sleep(3)
# page = driver.page_source
# df = pd.read_html(page)[0]

# if "Wind" in df:
#     df = df.drop(
#         ["Wind", "Athlete/Team", "Meet  Date  Place"], axis=1
#     )
# else:
#     df = df.drop(["Athlete/Team", "Meet  Date  Place"], axis=1)

# name_list = driver.find_elements(By.CLASS_NAME, "athlete")
# athlete_names = list(range(len(name_list)))
# for a, name in enumerate(name_list):
#     athlete_names[a] = (
#         name.get_attribute("innerHTML")
#         .split("\n")[2]
#         .split("<")[0]
#         .strip()
#     )
#     while len(athlete_names[a]) > 28:
#         athlete_names[a] = athlete_names[a][:-1]

# rows, columns = df.shape
# size = range(rows)

# schools = list(size)

# for b in size:
#     schools[b] = (
#         driver.find_elements(By.CLASS_NAME, "team")[b]
#         .get_attribute("innerHTML")
#         .split("\n")[2]
#         .split("<")[0]
#         .strip()
#     )

# addresses = [None] * rows
# cities = [None] * rows

# for c in size:

#     if schools[c] in state_school_list:
#         addresses[c] = move_sql_address(sql.cursor, schools[c], state)
#         cities[c] = move_sql_city(sql.cursor, schools[c], state)
#         continue

#     driver.get(ranking_url)

#     state_school_list.append(schools[c])
#     time.sleep(3)
#     school_url = (
#         driver.find_elements(By.CLASS_NAME, "team")[c]
#         .get_attribute("innerHTML")
#         .split('"')[1::2][0]
#     )

#     driver.get(school_url)
#     time.sleep(3)

#     elements = driver.find_elements(
#         By.CLASS_NAME, "align-horizontal"
#     )[:2]

#     for e in elements:
#         str_element = e.get_attribute("innerHTML")
#         if "," in str_element:
#             cities[c] = str_element.split(">")[1].split(",")[0]
#         elif "span" in str_element and "," not in str_element:
#             addresses[c] = str_element.split(">")[1].split("<")[0]

# if event in ["D", "J", "S", "HJ", "TJ", "LJ", "PV"]:
#     df["Mark"] = df["Mark"].apply(in_to_feet)
#     df["Mark"] = df["Mark"].apply(object_to_sql_object)

# if event in [
#     "100m",
#     "200m",
#     "400m",
#     "800m",
#     "1600m",
#     "3200m",
#     "100H",
#     "110H",
#     "300H",
#     "400H",
# ]:
#     df["Time"] = df["Time"].apply(time_to_seconds)
#     df["Time"] = df["Time"].apply(object_to_sql_object)

# event_coloumn = [event] * rows
# df.insert(2, "Event", event_coloumn)
# df.insert(3, "Name", athlete_names)
# df.insert(5, "School", schools)
# state_coloumn = [state] * rows
# df.insert(6, "State", state_coloumn)
# df.insert(7, "Address", addresses)
# df.insert(8, "City", cities)
# gender_coloumn = [gender] * rows
# df.insert(9, "Gender", gender_coloumn)

# df["Rank"] = df["Rank"].apply(object_to_sql_object)
# df["Grade"] = df["Grade"].apply(float_to_sql_object)

# df["Event"] = df["Event"].apply(object_to_sql_object)
# df["Name"] = df["Name"].apply(object_to_sql_object)
# df["School"] = df["School"].apply(object_to_sql_object)
# df["State"] = df["State"].apply(object_to_sql_object)
# df["Address"] = df["Address"].apply(object_to_sql_object)
# df["City"] = df["City"].apply(object_to_sql_object)
# df["Gender"] = df["Gender"].apply(object_to_sql_object)
