import mysql.connector
from mysql.connector import IntegrityError, ProgrammingError, InterfaceError
import subprocess, os
from dotenv import load_dotenv

load_dotenv()
class sql_helper:

    def __init__(self, connection=None, cursor=None):
        self.connection = connection
        self.cursor = cursor

        self.open_connect()

    def start_mysql(self):
        pass

    def open_connect(
        self, user=os.environ.get("MYSQL_USER"), password=os.environ.get("MYSQL_PASSWORD"), host=os.environ.get("MYSQL_HOST"), database=os.environ.get("MYSQL_DATABASE_NAME")
    ):

        self.connection = mysql.connector.connect(
            user=user,
            password=password,
            host=host,
            database=database,
            ssl_disabled=True,
        )

        self.connection.autocommit = True

        self.cursor = self.connection.cursor(buffered=True)

    def close_connect(self):
        self.connection.close()
        self.cursor.close()

    def create_natranktable(self, year):
        try:
            natranktable = f"""
                CREATE TABLE {str(year)}natranktable(
                    NatRanking INT,
                    Name VARCHAR (30),
                    Event VARCHAR (10),
                    Grade VARCHAR (5),
                    State VARCHAR (2)
                )
            """
        except ProgrammingError as err:
            if "1050 (42S01)" in str(err):
                print(err)
            elif "1064 (42000)" in str(err):
                raise ProgrammingError(str(err))
            else:
                raise ProgrammingError(str(err))

    def create_ranktable(self):
        try:
            ranktable = f"""
                CREATE TABLE ranktable(
                    Ranking INT,
                    TimeMark DECIMAL (6,2),
                    Event VARCHAR (10),
                    Name VARCHAR (30),
                    Grade VARCHAR (4),
                    School VARCHAR (50),
                    State VARCHAR (2),
                    Gender VARCHAR (5),
                    Year VARCHAR (4),
                    PRIMARY KEY (Ranking, TimeMark, Name, Year)
                );
            """
            self.cursor.execute(ranktable)
        # except InterfaceError as err:
        #     print("Table ranktable already exists")
        except ProgrammingError as err:
            if "1050 (42S01)" in str(err):
                print(err)
            elif "1064 (42000)" in str(err):
                raise ProgrammingError(str(err))
            else:
                raise ProgrammingError(str(err))

    def create_schooltable(self):
        try:
            schooltable = f"""
                CREATE TABLE schooltable(
                    School VARCHAR(50),
                    Address VARCHAR(50),
                    City VARCHAR(30),
                    State VARCHAR (2),
                    PRIMARY KEY (School, State)
                );
            """
            self.cursor.execute(schooltable)
        # except InterfaceError as err:
        #     print("Table schooltable already exists")
        except ProgrammingError as err:
            if '1050 (42S01)' in str(err):
                print(err)
            elif '1064 (42000)' in str(err):
                raise ProgrammingError(str(err))
            else:
                raise ProgrammingError(str(err))

    def create_timetable(self):
        try:
            timetable = """
                CREATE TABLE timetable(
                    date_updated DATE,
                    gender VARCHAR(5),
                    state VARCHAR(2),
                    year INT,
                    event VARCHAR(5),
                    PRIMARY KEY (gender, state, year, event)                    
                )
            """
            self.cursor.execute(timetable)
        # except InterfaceError as err:
        #     print("Table timetable already exists")
        except ProgrammingError as err:
            if "1050 (42S01)" in str(err):
                print(err)
            elif "1064 (42000)" in str(err):
                raise ProgrammingError(str(err))
            else:
                raise ProgrammingError(str(err))

    def remove_query(self, year, event, state, gender):
        try:
            remove_query = f"""
                DELETE FROM ranktable WHERE 
                Event = {event} AND
                State = {state} AND
                Gender = {gender} AND
                Year = {year};
            """
            self.cursor.execute(remove_query)
        except ProgrammingError as err:
            if "1054 (42S22)" in str(err):
                print(err)
            else:
                raise ProgrammingError(str(err))            

    def add_to_natranktable(self, year, ranking, name, event, grade, state):
        try:
            nat_query = f"""
                INSERT INTO {str(year)}natranktable(NatRanking, Name, Event, Grade, State)
                VALUES ({ranking},
                LEFT({name}, 30), 
                LEFT({event}, 10), {grade}, {state}                    
                )
            """
        except IntegrityError as err:
            print(err)

    def add_to_ranktable(self, year, ranking, timemark, event, name, grade, school, state, gender):

        try:
            rank_query = f"""
                INSERT INTO ranktable(Ranking, TimeMark, Event, Name, Grade, School, State, Gender, Year)
                VALUES ({ranking},{timemark},
                LEFT({event}, 10),
                LEFT({name}, 30), {grade},
                LEFT({school}, 50), {state}, {gender}, {year});
            """
            self.cursor.execute(rank_query)

        except IntegrityError as err:
            print(err)

    def add_to_schooltable(self, school, address, city, state):

        try:
            school_query = f"""
                INSERT INTO schooltable(School, Address, City, State)
                VALUES (LEFT({school}, 50),
                LEFT({address}, 50), 
                LEFT({city}, 30),{state});
            """
            self.cursor.execute(school_query)
        except IntegrityError as err:
            print(err)

    def add_to_timetable(self, date, gender, state, year, event):

        time_query = f"""
            REPLACE INTO timetable VALUES
            ({date}, {gender}, {state}, {year}, {event})
        """
        self.cursor.execute(time_query)

    def return_unupdated_events(self, year, date_updated):

        event_query = f"""
            SELECT gender, state, event, date_updated, year FROM timetable WHERE
            year = {year} AND
            date_updated < {date_updated}
        """

        self.cursor.execute(event_query)

        events = self.cursor.fetchall()

        return events
