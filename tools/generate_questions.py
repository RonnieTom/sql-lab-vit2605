# -*- coding: utf-8 -*-
"""Build the VIT2605 SQL practice bank and reject any question whose solution fails."""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "questions.json"

LABEL = {
    "select": "查询基础",
    "where": "条件筛选",
    "sort": "排序与前 N 笔",
    "agg": "汇总函数",
    "group": "分组",
    "join": "多表连接",
    "sub": "子查询",
    "fun": "函数与运算",
    "insert": "写入 INSERT",
    "update": "更改 UPDATE",
    "delete": "删除 DELETE",
    "ddl": "建立资料表",
    "constraint": "约束",
    "alter": "修改表结构",
    "view": "视图",
    "index": "索引",
    "txn": "事务",
    "mix": "综合练习",
}
CHAPTER = {
    "select": "5.3.1",
    "where": "5.3.1",
    "sort": "5.3.1",
    "agg": "5.3.1",
    "group": "5.3.1",
    "join": "5.3.1",
    "sub": "5.3.1",
    "fun": "5.3.1",
    "insert": "5.3.2",
    "update": "5.3.2",
    "delete": "5.3.2",
    "ddl": "4.2",
    "constraint": "4.5",
    "alter": "5.2",
    "view": "4.3",
    "index": "4.4",
    "txn": "2.1",
    "mix": "综合",
}
PREFIX = {
    "select": "SEL",
    "where": "WHR",
    "sort": "SRT",
    "agg": "AGG",
    "group": "GRP",
    "join": "JON",
    "sub": "SUB",
    "fun": "FUN",
    "insert": "INS",
    "update": "UPD",
    "delete": "DEL",
    "ddl": "DDL",
    "constraint": "CON",
    "alter": "ALT",
    "view": "VEW",
    "index": "IDX",
    "txn": "TXN",
    "mix": "MIX",
}


def lit(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    return "'" + str(value).replace("'", "''") + "'"


def insert_many(table, columns, rows):
    cols = ", ".join(columns)
    lines = []
    for row in rows:
        lines.append(
            f"INSERT INTO {table} ({cols}) VALUES ({', '.join(lit(v) for v in row)});"
        )
    return "\n".join(lines)


REGIONS = [
    (1, "Europe"),
    (2, "Americas"),
    (3, "Asia"),
    (4, "Middle East and Africa"),
]
COUNTRIES = [
    ("UK", "United Kingdom", 1),
    ("DE", "Germany", 1),
    ("FR", "France", 1),
    ("IT", "Italy", 1),
    ("US", "United States of America", 2),
    ("CA", "Canada", 2),
    ("BR", "Brazil", 2),
    ("CN", "China", 3),
    ("JP", "Japan", 3),
    ("IN", "India", 3),
    ("SG", "Singapore", 3),
    ("ZA", "South Africa", 4),
    ("EG", "Egypt", 4),
]
DEPARTMENTS = [
    (10, "Administration", 200, 1700),
    (20, "Marketing", 201, 1800),
    (30, "Purchasing", 114, 1700),
    (40, "Human Resources", 203, 2400),
    (50, "Shipping", 120, 1500),
    (60, "IT", 103, 1400),
    (70, "Public Relations", 204, 2700),
    (80, "Sales", 145, 2500),
    (90, "Executive", 100, 1700),
    (100, "Finance", 108, 1700),
    (110, "Accounting", 205, 1700),
    (120, "Treasury", None, 1700),
    (130, "Corporate Tax", None, 1700),
    (140, "Control And Credit", None, 1700),
    (150, "Shareholder Services", None, 1700),
    (160, "Benefits", None, 1700),
    (170, "Manufacturing", None, 1700),
    (180, "Construction", None, 1700),
    (190, "Contracting", None, 1700),
    (200, "Operations", None, 1700),
    (210, "IT Support", None, 1700),
    (220, "NOC", None, 1700),
    (230, "IT Helpdesk", None, 1700),
    (240, "Government Sales", None, 1700),
    (250, "Retail Sales", None, 1700),
    (260, "Recruiting", None, 1700),
    (270, "Payroll", None, 1700),
]
JOBS = [
    ("AD_PRES", "President", 20080, 40000),
    ("AD_VP", "Administration Vice President", 15000, 30000),
    ("AD_ASST", "Administration Assistant", 3000, 6000),
    ("FI_MGR", "Finance Manager", 8200, 16000),
    ("FI_ACCOUNT", "Accountant", 4200, 9000),
    ("AC_MGR", "Accounting Manager", 8200, 16000),
    ("AC_ACCOUNT", "Public Accountant", 4200, 9000),
    ("SA_MAN", "Sales Manager", 10000, 20000),
    ("SA_REP", "Sales Representative", 6000, 12000),
    ("PU_MAN", "Purchasing Manager", 8000, 15000),
    ("PU_CLERK", "Purchasing Clerk", 2500, 5500),
    ("ST_MAN", "Stock Manager", 5500, 8500),
    ("SH_CLERK", "Shipping Clerk", 2500, 5500),
    ("IT_PROG", "Programmer", 4000, 10000),
    ("MK_MAN", "Marketing Manager", 9000, 15000),
    ("MK_REP", "Marketing Representative", 4000, 9000),
    ("HR_REP", "Human Resources Representative", 4000, 9000),
    ("PR_REP", "Public Relations Representative", 4500, 10500),
    ("IT_INTERN", "IT Intern", 2500, 4000),
]
# employee_id, first_name, last_name, email, phone, hire_date, job_id, salary, commission, manager_id, department_id
EMPLOYEES = [
    (100, "Steven", "King", "SKING", "515.123.4567", "2003-06-17", "AD_PRES", 24000, None, None, 90),
    (101, "Neena", "Kochhar", "NKOCHHAR", "515.123.4568", "2005-09-21", "AD_VP", 17000, None, 100, 90),
    (102, "Lex", "De Haan", "LDEHAAN", "515.123.4569", "2001-01-13", "AD_VP", 17000, None, 100, 90),
    (103, "Alexander", "Hunold", "AHUNOLD", "590.423.4567", "2006-01-03", "IT_PROG", 9000, None, 102, 60),
    (104, "Bruce", "Ernst", "BERNST", "590.423.4568", "2007-05-21", "IT_PROG", 6000, None, 103, 60),
    (105, "David", "Austin", "DAUSTIN", "590.423.4569", "2005-06-25", "IT_PROG", 4800, None, 103, 60),
    (106, "Valli", "Pataballa", "VPATABAL", "590.423.4560", "2006-02-05", "IT_PROG", 4800, None, 103, 60),
    (107, "Diana", "Lorentz", "DLORENTZ", "590.423.5567", "2007-02-07", "IT_PROG", 4200, None, 103, 60),
    (108, "Nancy", "Greenberg", "NGREENBE", "515.124.4569", "2002-08-17", "FI_MGR", 12008, None, 101, 100),
    (109, "Daniel", "Faviet", "DFAVIET", "515.124.4169", "2002-08-16", "FI_ACCOUNT", 9000, None, 108, 100),
    (110, "John", "Chen", "JCHEN", "515.124.4269", "2005-09-28", "FI_ACCOUNT", 8200, None, 108, 100),
    (111, "Ismael", "Sciarra", "ISCIARRA", "515.124.4369", "2005-09-30", "FI_ACCOUNT", 7700, None, 108, 100),
    (112, "Jose Manuel", "Urman", "JMURMAN", "515.124.4469", "2006-03-07", "FI_ACCOUNT", 7800, None, 108, 100),
    (114, "Den", "Raphaely", "DRAPHEAL", "515.127.4561", "2002-12-07", "PU_MAN", 11000, None, 100, 30),
    (115, "Alexander", "Khoo", "AKHOO", "515.127.4562", "2003-05-18", "PU_CLERK", 3100, None, 114, 30),
    (116, "Shelli", "Baida", "SBAIDA", "515.127.4563", "2005-12-24", "PU_CLERK", 2900, None, 114, 30),
    (117, "Sigal", "Tobias", "STOBIAS", "515.127.4564", "2005-07-24", "PU_CLERK", 2800, None, 114, 30),
    (118, "Guy", "Himuro", "GHIMURO", "515.127.4565", "2006-11-15", "PU_CLERK", 2600, None, 114, 30),
    (119, "Karen", "Colmenares", "KCOLMENA", "515.127.4566", "2007-08-10", "PU_CLERK", 2500, None, 114, 30),
    (120, "Matthew", "Weiss", "MWEISS", "650.123.1234", "2004-07-18", "ST_MAN", 8000, None, 100, 50),
    (124, "Kevin", "Mourgos", "KMOURGOS", "650.123.5234", "2007-11-16", "ST_MAN", 5800, None, 100, 50),
    (145, "John", "Russell", "JRUSSEL", "011.44.1344.429268", "2004-10-01", "SA_MAN", 14000, 0.4, 100, 80),
    (146, "Karen", "Partners", "KPARTNER", "011.44.1344.467268", "2005-01-05", "SA_MAN", 13500, 0.3, 100, 80),
    (147, "Alberto", "Errazuriz", "AERRAZUR", "011.44.1344.429278", "2005-03-10", "SA_MAN", 12000, 0.3, 100, 80),
    (149, "Eleni", "Zlotkey", "EZLOTKEY", "011.44.1344.429018", "2008-01-29", "SA_MAN", 10500, 0.2, 100, 80),
    (150, "Peter", "Tucker", "PTUCKER", "011.44.1344.129268", "2005-01-30", "SA_REP", 10000, 0.3, 145, 80),
    (151, "David", "Bernstein", "DBERNSTE", "011.44.1344.345268", "2005-03-24", "SA_REP", 9500, 0.25, 145, 80),
    (152, "Peter", "Hall", "PHALL", "011.44.1344.478968", "2005-08-20", "SA_REP", 9000, 0.25, 145, 80),
    (156, "Janette", "King", "JKING", "011.44.1345.429268", "2004-01-30", "SA_REP", 10000, 0.35, 146, 80),
    (159, "Lindsey", "Smith", "LSMITH", "011.44.1345.729268", "2005-03-10", "SA_REP", 8000, 0.3, 146, 80),
    (171, "William", "Smith", "WSMITH", "011.44.1343.629268", "2007-02-23", "SA_REP", 7400, 0.15, 145, 80),
    (174, "Ellen", "Abel", "EABEL", "011.44.1644.429267", "2004-05-11", "SA_REP", 11000, 0.3, 149, 80),
    (178, "Kimberely", "Grant", "KGRANT", "011.44.1644.429263", "2007-05-24", "SA_REP", 7000, 0.15, 149, None),
    (180, "Winston", "Taylor", "WTAYLOR", "650.507.9876", "2006-01-24", "SH_CLERK", 3200, None, 120, 50),
    (181, "Jean", "Fleaur", "JFLEAUR", "650.507.9877", "2006-02-23", "SH_CLERK", 3100, None, 120, 50),
    (182, "Martha", "Sullivan", "MSULLIVA", "650.507.9878", "2007-06-21", "SH_CLERK", 2500, None, 120, 50),
    (184, "Nandita", "Sarchand", "NSARCHAN", "650.509.1876", "2004-01-27", "SH_CLERK", 4200, None, 120, 50),
    (185, "Alexis", "Bull", "ABULL", "650.509.2876", "2005-02-20", "SH_CLERK", 4100, None, 120, 50),
    (200, "Jennifer", "Whalen", "JWHALEN", "515.123.4444", "2003-09-17", "AD_ASST", 4400, None, 101, 10),
    (201, "Michael", "Hartstein", "MHARTSTE", "515.123.5555", "2004-02-17", "MK_MAN", 13000, None, 100, 20),
    (202, "Pat", "Fay", "PFAY", "603.123.6666", "2005-08-17", "MK_REP", 6000, None, 201, 20),
    (203, "Susan", "Mavris", "SMAVRIS", "515.123.7777", "2002-06-07", "HR_REP", 6500, None, 101, 40),
    (204, "Hermann", "Baer", "HBAER", "515.123.8888", "2002-06-07", "PR_REP", 10000, None, 101, 70),
    (205, "Shelley", "Higgins", "SHIGGINS", "515.123.8080", "2002-06-07", "AC_MGR", 12008, None, 101, 110),
    (206, "William", "Gietz", "WGIETZ", "515.123.8181", "2002-06-07", "AC_ACCOUNT", 8300, None, 205, 110),
]

CUSTOMERS = [
    (1, "Alice", "Chen", "Hong Kong", "55510001"),
    (2, "Bob", "Lee", "Kowloon", "55510002"),
    (3, "Carol", "Wong", "Sha Tin", "55510003"),
    (4, "David", "Chan", "Central", "55510004"),
    (5, "Eva", "Lam", "Tuen Mun", "55510005"),
    (6, "Frank", "Cheung", "Hong Kong", "55510006"),
    (7, "Grace", "Ho", "Kowloon", "55510007"),
    (8, "Henry", "Ma", "Sha Tin", "55510008"),
]
PRODUCTS = [
    (1, "Notebook", "Stationery", 28, 100),
    (2, "Pen", "Stationery", 6, 200),
    (3, "USB Cable", "Electronics", 35, 80),
    (4, "Mouse", "Electronics", 79, 50),
    (5, "Keyboard", "Electronics", 129, 40),
    (6, "Mug", "Home", 42, 60),
    (7, "Lamp", "Home", 88, 30),
    (8, "Backpack", "Bags", 199, 25),
    (9, "Headset", "Electronics", 159, 35),
    (10, "Notebook Pro", "Stationery", 48, 70),
]
ORDERS = [
    (1, 1, "2024-03-01", "PAID"),
    (2, 2, "2024-03-02", "SHIPPED"),
    (3, 1, "2024-03-05", "CANCELLED"),
    (4, 3, "2024-03-08", "PAID"),
    (5, 4, "2024-03-11", "NEW"),
    (6, 5, "2024-03-15", "SHIPPED"),
    (7, 6, "2024-04-01", "PAID"),
    (8, 7, "2024-04-02", "NEW"),
    (9, 2, "2024-04-09", "SHIPPED"),
    (10, 8, "2024-04-12", "CANCELLED"),
]
ORDER_ITEMS = [
    (1, 1, 1, 2, 28),
    (2, 1, 3, 1, 35),
    (3, 2, 4, 1, 79),
    (4, 2, 5, 1, 129),
    (5, 3, 2, 3, 6),
    (6, 4, 8, 1, 199),
    (7, 4, 6, 2, 42),
    (8, 5, 9, 1, 159),
    (9, 6, 7, 2, 88),
    (10, 7, 10, 1, 48),
    (11, 7, 2, 4, 6),
    (12, 9, 5, 2, 129),
    (13, 10, 1, 1, 28),
]
BOOKS = [
    (1, "SQL Basics", "Ada Chan", "Database", 320, 4),
    (2, "Oracle Lab", "Ben Wong", "Database", 280, 3),
    (3, "Python Start", "Cindy Au", "Programming", 260, 5),
    (4, "Web Design", "Dan Ng", "Web", 240, 2),
    (5, "Network Plus", "Eva Lam", "Network", 300, 3),
    (6, "Data Model", "Frank Ho", "Database", 350, 2),
    (7, "Java Seed", "Grace Ma", "Programming", 270, 4),
    (8, "UI Patterns", "Henry Lee", "Web", 230, 3),
    (9, "Cloud Intro", "Ivy Cheung", "Network", 310, 2),
    (10, "Algorithm", "Joy Park", "Programming", 290, 6),
]
MEMBERS = [
    (1, "Amy Tsang", "Kowloon", "2022-01-10"),
    (2, "Brian Ip", "Hong Kong", "2022-03-02"),
    (3, "Cindy Poon", "Sha Tin", "2022-06-18"),
    (4, "Derek Yip", "Kowloon", "2023-01-09"),
    (5, "Emily Kwan", "Tuen Mun", "2023-04-21"),
    (6, "Felix Or", "Hong Kong", "2023-08-30"),
]
LOANS = [
    (1, 1, 1, "2024-01-05", "2024-01-20"),
    (2, 2, 1, "2024-02-01", None),
    (3, 3, 2, "2024-02-11", "2024-02-28"),
    (4, 5, 3, "2024-03-01", None),
    (5, 6, 3, "2024-03-02", "2024-03-18"),
    (6, 7, 4, "2024-03-15", None),
    (7, 4, 5, "2024-04-01", "2024-04-12"),
    (8, 8, 6, "2024-04-03", None),
    (9, 9, 2, "2024-04-20", "2024-05-02"),
    (10, 10, 4, "2024-05-05", None),
]
TOURS = [
    ("TI001", "Go Japan", "2024-03-01", 5, "Japan", "N", 5000),
    ("TI002", "Go Taiwan", "2024-04-12", 10, "Taiwan", "Y", 3000),
    ("TI003", "Go Korea", "2024-05-02", 6, "Korea", "N", 4200),
    ("TI004", "Go Thailand", "2024-06-18", 7, "Thailand", "Y", 3900),
    ("TI005", "Go Hong Kong", "2024-07-01", 3, "Hong Kong", "N", 1500),
]
COURSES = [
    ("IT101", "Database", 4, 15, 26),
    ("IT102", "Web", 3, 12, 26),
    ("IT103", "Network", 4, 15, 30),
]
STUDENTS = [
    ("S001", "Amy Cheung", "IT101", "F", "2024-09-01", "90001001", "F5"),
    ("S002", "Ben Wong", "IT101", "M", "2024-09-01", "90001002", "F5"),
    ("S003", "Cindy Au", "IT102", "F", "2024-09-02", "90001003", "F7"),
    ("S004", "Dan Ng", "IT103", "M", "2024-09-03", "90001004", "F5"),
    ("S005", "Eva Lam", "IT102", "F", "2024-09-05", "90001005", "F7"),
]


def build_setups():
    hr = """
CREATE TABLE regions (
  region_id INTEGER PRIMARY KEY,
  region_name TEXT NOT NULL
);
CREATE TABLE countries (
  country_id TEXT PRIMARY KEY,
  country_name TEXT NOT NULL,
  region_id INTEGER NOT NULL,
  FOREIGN KEY (region_id) REFERENCES regions(region_id)
);
CREATE TABLE departments (
  department_id INTEGER PRIMARY KEY,
  department_name TEXT NOT NULL,
  manager_id INTEGER,
  location_id INTEGER
);
CREATE TABLE jobs (
  job_id TEXT PRIMARY KEY,
  job_title TEXT NOT NULL,
  min_salary INTEGER,
  max_salary INTEGER
);
CREATE TABLE employees (
  employee_id INTEGER PRIMARY KEY,
  first_name TEXT,
  last_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  phone_number TEXT,
  hire_date TEXT,
  job_id TEXT,
  salary INTEGER,
  commission_pct REAL,
  manager_id INTEGER,
  department_id INTEGER,
  FOREIGN KEY (department_id) REFERENCES departments(department_id),
  FOREIGN KEY (job_id) REFERENCES jobs(job_id)
);
"""
    hr += insert_many("regions", ["region_id", "region_name"], REGIONS) + "\n"
    hr += insert_many("countries", ["country_id", "country_name", "region_id"], COUNTRIES) + "\n"
    hr += insert_many(
        "departments",
        ["department_id", "department_name", "manager_id", "location_id"],
        DEPARTMENTS,
    ) + "\n"
    hr += insert_many("jobs", ["job_id", "job_title", "min_salary", "max_salary"], JOBS) + "\n"
    hr += insert_many(
        "employees",
        [
            "employee_id", "first_name", "last_name", "email", "phone_number",
            "hire_date", "job_id", "salary", "commission_pct", "manager_id", "department_id",
        ],
        EMPLOYEES,
    )

    shop = """
CREATE TABLE customers (
  customer_id INTEGER PRIMARY KEY,
  first_name TEXT NOT NULL,
  last_name TEXT NOT NULL,
  city TEXT,
  phone TEXT UNIQUE
);
CREATE TABLE products (
  product_id INTEGER PRIMARY KEY,
  product_name TEXT NOT NULL,
  category TEXT,
  price REAL NOT NULL,
  stock INTEGER NOT NULL
);
CREATE TABLE orders (
  order_id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL,
  order_date TEXT NOT NULL,
  status TEXT NOT NULL,
  FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);
CREATE TABLE order_items (
  item_id INTEGER PRIMARY KEY,
  order_id INTEGER NOT NULL,
  product_id INTEGER NOT NULL,
  qty INTEGER NOT NULL,
  unit_price REAL NOT NULL,
  FOREIGN KEY (order_id) REFERENCES orders(order_id),
  FOREIGN KEY (product_id) REFERENCES products(product_id)
);
"""
    shop += insert_many("customers", ["customer_id", "first_name", "last_name", "city", "phone"], CUSTOMERS) + "\n"
    shop += insert_many("products", ["product_id", "product_name", "category", "price", "stock"], PRODUCTS) + "\n"
    shop += insert_many("orders", ["order_id", "customer_id", "order_date", "status"], ORDERS) + "\n"
    shop += insert_many("order_items", ["item_id", "order_id", "product_id", "qty", "unit_price"], ORDER_ITEMS)

    library = """
CREATE TABLE books (
  book_id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  author TEXT NOT NULL,
  category TEXT,
  price INTEGER,
  stock INTEGER
);
CREATE TABLE members (
  member_id INTEGER PRIMARY KEY,
  member_name TEXT NOT NULL,
  city TEXT,
  join_date TEXT
);
CREATE TABLE loans (
  loan_id INTEGER PRIMARY KEY,
  book_id INTEGER NOT NULL,
  member_id INTEGER NOT NULL,
  loan_date TEXT NOT NULL,
  return_date TEXT,
  FOREIGN KEY (book_id) REFERENCES books(book_id),
  FOREIGN KEY (member_id) REFERENCES members(member_id)
);
"""
    library += insert_many("books", ["book_id", "title", "author", "category", "price", "stock"], BOOKS) + "\n"
    library += insert_many("members", ["member_id", "member_name", "city", "join_date"], MEMBERS) + "\n"
    library += insert_many(
        "loans",
        ["loan_id", "book_id", "member_id", "loan_date", "return_date"],
        LOANS,
    )

    tour = """
CREATE TABLE tour (
  tour_id TEXT PRIMARY KEY,
  tour_name TEXT NOT NULL UNIQUE,
  start_date TEXT NOT NULL,
  no_of_days INTEGER,
  destination TEXT DEFAULT 'Hong Kong',
  extra_fee TEXT CHECK (extra_fee IN ('Y', 'N')),
  tour_fee INTEGER
);
"""
    tour += insert_many(
        "tour",
        ["tour_id", "tour_name", "start_date", "no_of_days", "destination", "extra_fee", "tour_fee"],
        TOURS,
    )

    staff = """
CREATE TABLE emps (
  employee_id INTEGER PRIMARY KEY,
  employee_name TEXT,
  report_date TEXT,
  status TEXT DEFAULT 'ACTIVE',
  resume TEXT
);
INSERT INTO emps (employee_id, employee_name, report_date, status, resume)
VALUES (1, 'Amy Cheung', '2024-01-08', 'ACTIVE', NULL);
INSERT INTO emps (employee_id, employee_name, report_date, status, resume)
VALUES (2, 'Ben Wong', '2024-02-01', 'LEAVE', NULL);
INSERT INTO emps (employee_id, employee_name, report_date, status)
VALUES (3, 'Cindy Au', '2024-03-12', 'ACTIVE');
"""

    school = """
CREATE TABLE course (
  course_code TEXT PRIMARY KEY,
  course_name TEXT NOT NULL,
  qf_level INTEGER,
  credit_pt INTEGER,
  duration INTEGER DEFAULT 26
);
CREATE TABLE student (
  student_id TEXT PRIMARY KEY,
  student_name TEXT,
  course_code TEXT,
  gender TEXT,
  join_date TEXT,
  telephone TEXT UNIQUE,
  education TEXT NOT NULL,
  FOREIGN KEY (course_code) REFERENCES course(course_code)
);
"""
    school += insert_many(
        "course",
        ["course_code", "course_name", "qf_level", "credit_pt", "duration"],
        COURSES,
    ) + "\n"
    school += insert_many(
        "student",
        ["student_id", "student_name", "course_code", "gender", "join_date", "telephone", "education"],
        STUDENTS,
    )
    return {
        "hr": hr.strip(),
        "shop": shop.strip(),
        "library": library.strip(),
        "tour": tour.strip(),
        "staff": staff.strip(),
        "school": school.strip(),
        "empty": "SELECT 1;",
    }


SETUPS = {}


def split_sql(sql):
    parts = []
    buf = []
    quote = None
    i = 0
    n = len(sql)
    while i < n:
        c = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if quote:
            buf.append(c)
            if c == quote:
                if nxt == quote:
                    buf.append(nxt)
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if c in ("'", '"'):
            quote = c
            buf.append(c)
            i += 1
            continue
        if c == "-" and nxt == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            continue
        if c == "/" and nxt == "*":
            i += 2
            while i < n - 1 and not (sql[i] == "*" and sql[i + 1] == "/"):
                i += 1
            i += 2
            continue
        if c == ";":
            text = "".join(buf).strip()
            if text:
                parts.append(text)
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    text = "".join(buf).strip()
    if text:
        parts.append(text)
    return parts


def connect(setup_name, extra=""):
    con = sqlite3.connect(":memory:")
    con.isolation_level = None
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SETUPS[setup_name])
    if extra and extra.strip():
        con.executescript(extra)
    con.execute("CREATE TABLE IF NOT EXISTS dual (dummy TEXT)")
    con.execute("INSERT INTO dual SELECT 'X' WHERE NOT EXISTS (SELECT 1 FROM dual)")
    return con


def run_parts(con, sql):
    result = None
    for part in split_sql(sql):
        cur = con.execute(part)
        if cur.description:
            result = ([d[0] for d in cur.description], cur.fetchall())
        else:
            result = None
    return result


def signature(con):
    chunks = []
    rows = con.execute(
        """
        SELECT type, name, COALESCE(sql, '')
        FROM sqlite_master
        WHERE name NOT LIKE 'sqlite_%' AND lower(name) <> 'dual'
        ORDER BY type, name
        """
    ).fetchall()
    chunks.append(repr(rows))
    for typ, name, _sql in rows:
        if typ in ("table", "view"):
            data = con.execute(f'SELECT * FROM "{name}"').fetchall()
            chunks.append(name + repr(data))
    return "\n".join(chunks)


def probe_result(con, sql):
    con.execute("SAVEPOINT sqllab_probe")
    ok = True
    try:
        for part in split_sql(sql):
            con.execute(part)
    except sqlite3.Error:
        ok = False
    finally:
        con.execute("ROLLBACK TO sqllab_probe")
        con.execute("RELEASE sqllab_probe")
    return ok


class Bank:
    def __init__(self):
        self.questions = []
        self.counts = {}

    def add(
        self,
        category,
        difficulty,
        title,
        prompt,
        solution,
        setup="hr",
        extra="",
        mode="query",
        hints=None,
        source="",
        probes=None,
        must_contain=None,
        expect_same=False,
    ):
        self.counts[category] = self.counts.get(category, 0) + 1
        number = self.counts[category]
        qid = f"{PREFIX[category]}-{number:03d}"
        if hints is None:
            hints = [
                "先对照右侧数据表里的字段名，再写 SQL。",
                "字符串用英文单引号，数字不要加引号。",
                "写完按 Shift+Enter 运行。全形逗号、引号和括号会直接报错。",
            ]
        self.questions.append(
            {
                "id": qid,
                "category": category,
                "categoryLabel": LABEL[category],
                "chapter": CHAPTER[category],
                "source": source,
                "difficulty": difficulty,
                "title": title,
                "prompt": prompt.strip(),
                "hints": hints,
                "starter": f"-- {qid} {title}\n-- Shift+Enter 运行\n\n",
                "setup": setup,
                "extra": extra.strip(),
                "solution": solution.strip(),
                "mode": mode,
                "mustContain": must_contain or [],
                "expectSame": expect_same,
                "probes": probes or [],
            }
        )


def validate(bank):
    errors = []
    for q in bank.questions:
        try:
            before = connect(q["setup"], q["extra"])
            before_sig = signature(before)
            after = connect(q["setup"], q["extra"])
            result = run_parts(after, q["solution"])
            if q["mode"] == "query":
                if result is None or len(result[1]) == 0:
                    errors.append(f"{q['id']} empty or not a query: {q['title']}")
            else:
                after_sig = signature(after)
                changed = before_sig != after_sig
                if q["expectSame"] and changed:
                    errors.append(f"{q['id']} expected no change: {q['title']}")
                if not q["expectSame"] and not changed:
                    errors.append(f"{q['id']} solution changed nothing: {q['title']}")
            for probe in q["probes"]:
                fresh = connect(q["setup"], q["extra"])
                run_parts(fresh, q["solution"])
                got = probe_result(fresh, probe["sql"])
                if got != probe["ok"]:
                    errors.append(
                        f"{q['id']} probe mismatch want {probe['ok']} got {got}: {probe.get('message')}"
                    )
            low = q["solution"].lower()
            for kw in q["mustContain"]:
                if not re.search(r"\b" + re.escape(kw.lower()) + r"\b", low):
                    errors.append(f"{q['id']} solution missing {kw}")
            before.close()
            after.close()
        except Exception as exc:
            errors.append(f"{q['id']} {q['title']}: {type(exc).__name__}: {exc}")
    return errors


def add_hr_questions(bank):
    con = connect("hr")
    bank.add(
        "select", 1, "列出全部员工",
        "查询资料表 `employees` 的全部字段。\n这是讲义例 1：`SELECT *`。",
        "SELECT * FROM employees",
        source="例1",
    )
    bank.add(
        "select", 1, "列出全部部门",
        "查询资料表 `departments` 的全部字段。",
        "SELECT * FROM departments",
    )
    bank.add(
        "select", 1, "列出全部工种",
        "查询资料表 `jobs` 的全部字段。",
        "SELECT * FROM jobs",
    )
    bank.add(
        "select", 1, "列出全部国家",
        "查询资料表 `countries` 的全部字段。",
        "SELECT * FROM countries",
    )
    bank.add(
        "select", 1, "列出全部地区",
        "查询资料表 `regions` 的全部字段。",
        "SELECT * FROM regions",
    )
    projections = [
        ("员工编号与姓氏", "employee_id, last_name", "例2"),
        ("姓名、部门与电话", "employee_id, last_name, department_id, phone_number", "例2"),
        ("姓名与薪金", "first_name, last_name, salary", ""),
        ("联络方式", "first_name, last_name, email, phone_number", "课堂练习 Ex1"),
        ("入职日期", "employee_id, last_name, hire_date, job_id", ""),
        ("薪金与佣金", "employee_id, last_name, salary, commission_pct", ""),
        ("工种范围", "job_id, job_title, min_salary, max_salary", ""),
        ("部门与地点", "department_id, department_name, location_id", ""),
        ("国家与地区编号", "country_id, country_name, region_id", ""),
        ("经理编号", "employee_id, last_name, manager_id, department_id", ""),
    ]
    for title, cols, source in projections:
        col_sql = ", ".join(c.strip() for c in cols.split(","))
        bank.add(
            "select", 1, title,
            f"从 `employees` 或题目字段所属的资料表中，按这个顺序查出：`{cols}`。\n不要使用 `SELECT *`。",
            f"SELECT {col_sql}\nFROM {'jobs' if 'job_title' in cols else 'departments' if 'department_name' in cols else 'countries' if 'country_name' in cols else 'employees'}",
            source=source,
            hints=[
                "SELECT 后面按题目顺序写字段，字段之间用英文逗号。",
                f"需要的字段是 {cols}。",
                "FROM 后面写这些字段所在的资料表。",
            ],
        )
    bank.add(
        "fun", 1, "计算年薪",
        "从 `employees` 查出 `first_name`, `last_name`, `salary`，再计算年薪。\n年薪 = `salary * 12`，列名用 `year_salary`。\n对应讲义例 5。",
        "SELECT first_name, last_name, salary, salary * 12 AS year_salary\nFROM employees",
        source="例5",
        hints=[
            "新列写在 SELECT 里：salary * 12 AS year_salary。",
            "乘号是英文 *，别名用 AS。",
            "课程里带空格的别名要加双引号；本题别名没有空格。",
        ],
    )
    bank.add(
        "fun", 1, "把姓名连成一句",
        "从 `employees` 用 `||` 把名字连成一列 `full_name`。\n格式是：名、一个空格、姓。\n同时查出 `employee_id`。按 `employee_id` 从小到大。\n对应讲义例 6 的连接写法。",
        "SELECT employee_id, first_name || ' ' || last_name AS full_name\nFROM employees\nORDER BY employee_id",
        source="例6",
        hints=[
            "连接字符串用 ||，空格写成 ' '。",
            "SELECT employee_id, first_name || ' ' || last_name AS full_name。",
            "ORDER BY employee_id。",
        ],
    )
    bank.add(
        "fun", 2, "佣金为空时当作 0",
        "查出 `employee_id`, `last_name`, `commission_pct`。\n如果佣金是空值，显示 0，列名仍用 `commission_pct`。\n按 `employee_id` 从小到大。\n课程函数是 NVL，本环境写 IFNULL。写 NVL 也会被接受。",
        "SELECT employee_id, last_name, IFNULL(commission_pct, 0) AS commission_pct\nFROM employees\nORDER BY employee_id",
        hints=[
            "IFNULL(commission_pct, 0) 可以把 NULL 换成 0。",
            "课程写法是 NVL(commission_pct, 0)。",
            "别名写成 commission_pct，这样列名和题目一致。",
        ],
    )
    bank.add(
        "fun", 2, "薪金等级",
        "查出 `employee_id`, `last_name`, `salary` 和等级 `grade`。\n`salary >= 15000` 为 A，`salary >= 8000` 为 B，其余为 C。\n按 `employee_id` 从小到大。",
        """SELECT employee_id, last_name, salary,
CASE
  WHEN salary >= 15000 THEN 'A'
  WHEN salary >= 8000 THEN 'B'
  ELSE 'C'
END AS grade
FROM employees
ORDER BY employee_id""",
        hints=[
            "用 CASE WHEN ... THEN ... ELSE ... END。",
            "先判断 15000，再判断 8000。",
            "等级列命名为 grade。",
        ],
    )
    bank.add(
        "fun", 1, "数字与字符串相加",
        "计算 `5 + '10'`，列名 `result`。\n从虚拟表 `dual` 查询。讲义说明这是隐性转换，结果应为数值 15。",
        "SELECT 5 + '10' AS result FROM dual",
        source="5.3.1 隐性转换",
        hints=[
            "SELECT 5 + '10' AS result FROM dual。",
            "加号会把字符串 '10' 转成数字。",
            "dual 是一行的虚拟表，课程和本环境都可以用。",
        ],
    )
    bank.add(
        "fun", 1, "数字与字符串连接",
        "用 `||` 连接 `5` 和 `'10'`，列名 `result`。从 `dual` 查询。\n结果应为字符串 510。",
        "SELECT 5 || '10' AS result FROM dual",
        hints=[
            "连接用 ||，不是加号。",
            "SELECT 5 || '10' AS result FROM dual。",
            "列名是 result。",
        ],
    )
    bank.add(
        "fun", 2, "三个字母的名字",
        "找出 `first_name` 长度正好是 3 的员工。\n显示 `employee_id`, `first_name`。按 `employee_id` 从小到大。\n讲义例 12 用 `LIKE '__'` 表示两个字符；本题用 length 练习三个字符。",
        "SELECT employee_id, first_name\nFROM employees\nWHERE length(first_name) = 3\nORDER BY employee_id",
        hints=[
            "length(first_name) = 3。",
            "SQLite 与 Oracle 都有 LENGTH。",
            "记得 ORDER BY employee_id。",
        ],
    )
    bank.add(
        "fun", 1, "姓氏改成大写",
        "查询部门 60 的员工。\n显示 `employee_id` 和 `upper(last_name)`，列名 `last_name_upper`。\n按 `employee_id` 从小到大。",
        "SELECT employee_id, upper(last_name) AS last_name_upper\nFROM employees\nWHERE department_id = 60\nORDER BY employee_id",
    )
    bank.add(
        "fun", 2, "电话前三位",
        "查询部门 90。\n显示 `employee_id` 和电话号码前 3 个字符，列名 `prefix`。\n按 `employee_id` 从小到大。",
        "SELECT employee_id, substr(phone_number, 1, 3) AS prefix\nFROM employees\nWHERE department_id = 90\nORDER BY employee_id",
        hints=[
            "substr(phone_number, 1, 3)，起始位置从 1 算。",
            "Oracle 的 SUBSTR 在本环境写成 substr。",
            "WHERE department_id = 90。",
        ],
    )
    bank.add(
        "fun", 2, "工种薪金差距",
        "从 `jobs` 查出 `job_id`, `min_salary`, `max_salary`。\n再计算 `max_salary - min_salary`，列名 `salary_gap`。\n按 `job_id` 从小到大。",
        "SELECT job_id, min_salary, max_salary, max_salary - min_salary AS salary_gap\nFROM jobs\nORDER BY job_id",
    )
    bank.add(
        "fun", 2, "日薪估算",
        "查出 `employee_id`, `last_name`, `salary`。\n日薪按薪金除以 30，保留 2 位小数，列名 `day_salary`。\n只看部门 80。按 `employee_id` 从小到大。",
        "SELECT employee_id, last_name, salary, ROUND(salary / 30.0, 2) AS day_salary\nFROM employees\nWHERE department_id = 80\nORDER BY employee_id",
    )

    for op, label in ((">", "高于"), (">=", "不低于"), ("<", "低于"), ("<=", "不高于")):
        for amount in (4000, 6000, 8000, 10000, 12000, 15000):
            bank.add(
                "where", 1, f"薪金{label} {amount}",
                f"从 `employees` 查出 `employee_id`, `last_name`, `job_id`, `salary`。\n只保留薪金{label} {amount} 的员工。",
                f"SELECT employee_id, last_name, job_id, salary\nFROM employees\nWHERE salary {op} {amount}",
                hints=[
                    f"WHERE salary {op} {amount}。",
                    "比较数字时不要加引号。",
                    "字段顺序：employee_id, last_name, job_id, salary。",
                ],
            )
    dept_ids = [
        row[0]
        for row in con.execute(
            "SELECT DISTINCT department_id FROM employees WHERE department_id IS NOT NULL ORDER BY department_id"
        )
    ]
    for dep in dept_ids:
        bank.add(
            "where", 1, f"部门 {dep} 的员工",
            f"从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `job_id`。\n只要 `department_id` 等于 {dep} 的记录。",
            f"SELECT employee_id, first_name, last_name, job_id\nFROM employees\nWHERE department_id = {dep}",
        )
    jobs = [
        row[0]
        for row in con.execute("SELECT DISTINCT job_id FROM employees ORDER BY job_id")
    ]
    for job in jobs:
        bank.add(
            "where", 1, f"工种 {job}",
            f"从 `employees` 查出 `employee_id`, `last_name`, `salary`。\n只要 `job_id` 等于 `{job}` 的员工。",
            f"SELECT employee_id, last_name, salary\nFROM employees\nWHERE job_id = '{job}'",
            hints=[
                f"WHERE job_id = '{job}'。工种代码要加英文单引号。",
                "大小写必须和资料表里一致。",
                "字段是 employee_id, last_name, salary。",
            ],
        )
    for low, high in ((2500, 4000), (4000, 8000), (8000, 12000), (10000, 20000), (15000, 25000)):
        bank.add(
            "where", 1, f"薪金介于 {low} 和 {high}",
            f"从 `employees` 查出 `employee_id`, `last_name`, `salary`。\n薪金要在 {low} 和 {high} 之间，包含两端。\n讲义例 18 使用 BETWEEN。",
            f"SELECT employee_id, last_name, salary\nFROM employees\nWHERE salary BETWEEN {low} AND {high}",
            source="例18",
            hints=[
                f"WHERE salary BETWEEN {low} AND {high}。",
                "BETWEEN 包含两端。",
                "也可以写成 >= 和 <=，结果相同即可。",
            ],
        )
    for start, end, label in (
        ("2002-01-01", "2003-12-31", "2002 到 2003 年入职"),
        ("2005-01-01", "2005-12-31", "2005 年入职"),
        ("2007-01-01", "2008-12-31", "2007 到 2008 年入职"),
    ):
        bank.add(
            "where", 2, label,
            f"从 `employees` 查出 `employee_id`, `last_name`, `hire_date`。\n入职日期在 `{start}` 和 `{end}` 之间，包含两端。\n本环境日期写成 YYYY-MM-DD。",
            f"SELECT employee_id, last_name, hire_date\nFROM employees\nWHERE hire_date BETWEEN '{start}' AND '{end}'",
            hints=[
                "日期当字符串比较，格式是 'YYYY-MM-DD'。",
                f"WHERE hire_date BETWEEN '{start}' AND '{end}'。",
                "课程里的 DD-MON-YY 在本环境改成这个格式。",
            ],
        )
    for low, high in ((100, 110), (145, 160), (180, 206)):
        bank.add(
            "where", 1, f"员工编号 {low} 到 {high}",
            f"从 `employees` 查出 `employee_id`, `last_name`, `department_id`。\n`employee_id` 在 {low} 和 {high} 之间，包含两端。",
            f"SELECT employee_id, last_name, department_id\nFROM employees\nWHERE employee_id BETWEEN {low} AND {high}",
        )
    for pattern, blurb in (
        ("C%", "部门名称以 C 开头"),
        ("S%", "部门名称以 S 开头"),
        ("%ing", "部门名称以 ing 结尾"),
        ("%Sales%", "部门名称包含 Sales"),
    ):
        bank.add(
            "where", 1, blurb,
            f"从 `departments` 查出 `department_id`, `department_name`。\n`department_name` 符合模式 `{pattern}`。\n`%` 代表任意长度的文字。对应讲义 LIKE 例子。",
            f"SELECT department_id, department_name\nFROM departments\nWHERE department_name LIKE '{pattern}'",
            source="例10",
            hints=[
                f"WHERE department_name LIKE '{pattern}'。",
                "% 可以代表零个或多个字符。",
                "模式要用英文单引号。",
            ],
        )
    first_names = [row[0] for row in con.execute("SELECT first_name FROM employees")]
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        hits = [name for name in first_names if name.startswith(ch)]
        if len(hits) < 2:
            continue
        bank.add(
            "where", 1, f"名字以 {ch} 开头",
            f"从 `employees` 查出 `employee_id`, `first_name`, `last_name`。\n`first_name` 以字母 {ch} 开头。",
            f"SELECT employee_id, first_name, last_name\nFROM employees\nWHERE first_name LIKE '{ch}%'",
            hints=[
                f"WHERE first_name LIKE '{ch}%'。",
                "LIKE 区分大小写，资料里的名字首字母是大写。",
                "这是讲义 Ex5 同一类题目。",
            ],
        )
    last_names = [row[0] for row in con.execute("SELECT last_name FROM employees")]
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        hits = [name for name in last_names if name.startswith(ch)]
        if len(hits) < 2:
            continue
        bank.add(
            "where", 1, f"姓氏以 {ch} 开头",
            f"从 `employees` 查出 `employee_id`, `last_name`, `salary`。\n`last_name` 以字母 {ch} 开头。",
            f"SELECT employee_id, last_name, salary\nFROM employees\nWHERE last_name LIKE '{ch}%'",
        )
    for name in ("David", "John", "Peter", "William", "Karen", "Alexander", "Jennifer", "Susan"):
        bank.add(
            "where", 1, f"名字是 {name}",
            f"从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `phone_number`。\n`first_name` 等于 {name}。\n这和课堂练习 Ex3 同一类。",
            f"SELECT employee_id, first_name, last_name, phone_number\nFROM employees\nWHERE first_name = '{name}'",
            source="课堂练习 Ex3" if name == "David" else "",
        )
    for name in ("King", "Smith", "Chen", "Taylor"):
        bank.add(
            "where", 1, f"姓氏是 {name}",
            f"从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `job_id`。\n`last_name` 等于 {name}。",
            f"SELECT employee_id, first_name, last_name, job_id\nFROM employees\nWHERE last_name = '{name}'",
        )
    bank.add(
        "where", 2, "William 或 Smith",
        "从 `employees` 查出 `employee_id`, `first_name`, `last_name`。\n`first_name` 是 William，或者 `last_name` 是 Smith。\n对应讲义例 13。",
        "SELECT employee_id, first_name, last_name\nFROM employees\nWHERE first_name = 'William' OR last_name = 'Smith'",
        source="例13",
        hints=["两个条件用 OR 连接。", "每个字符串各自加引号。", "不要写成 first_name = 'William' OR 'Smith'。"],
    )
    bank.add(
        "where", 1, "William Smith",
        "从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `salary`。\n名字是 William 并且姓氏是 Smith。对应讲义例 14。",
        "SELECT employee_id, first_name, last_name, salary\nFROM employees\nWHERE first_name = 'William' AND last_name = 'Smith'",
        source="例14",
    )
    bank.add(
        "where", 2, "销售部高薪员工",
        "从 `employees` 查出 `employee_id`, `last_name`, `salary`。\n部门是 80，而且薪金不低于 10000。",
        "SELECT employee_id, last_name, salary\nFROM employees\nWHERE department_id = 80 AND salary >= 10000",
    )
    bank.add(
        "where", 2, "有佣金的高薪员工",
        "从 `employees` 查出 `employee_id`, `last_name`, `salary`, `commission_pct`。\n佣金不是空值，而且薪金高于 8000。",
        "SELECT employee_id, last_name, salary, commission_pct\nFROM employees\nWHERE commission_pct IS NOT NULL AND salary > 8000",
        hints=["空值要用 IS NOT NULL，不能写 = NULL。", "两个条件都要成立，用 AND。", "佣金列也要选出来。"],
    )
    bank.add(
        "where", 2, "IT 或销售经理",
        "从 `employees` 查出 `employee_id`, `last_name`, `job_id`。\n工种是 IT_PROG 或 SA_MAN。",
        "SELECT employee_id, last_name, job_id\nFROM employees\nWHERE job_id = 'IT_PROG' OR job_id = 'SA_MAN'",
    )
    bank.add(
        "where", 2, "2006 年后入职的程序员",
        "从 `employees` 查出 `employee_id`, `last_name`, `hire_date`。\n工种是 IT_PROG，而且入职日期晚于 2006-01-01，不包含这一天。",
        "SELECT employee_id, last_name, hire_date\nFROM employees\nWHERE job_id = 'IT_PROG' AND hire_date > '2006-01-01'",
    )
    bank.add(
        "where", 1, "没有佣金的员工",
        "从 `employees` 查出 `employee_id`, `last_name`, `commission_pct`。\n只要佣金是空值的记录。对应讲义 IS NULL。",
        "SELECT employee_id, last_name, commission_pct\nFROM employees\nWHERE commission_pct IS NULL",
        source="例27",
        hints=["判断空值写 IS NULL。", "= NULL 不会得到这些行。", "空值在结果里会显示为 NULL。"],
    )
    bank.add(
        "where", 1, "有佣金的员工",
        "从 `employees` 查出 `employee_id`, `last_name`, `job_id`, `commission_pct`。\n只要佣金不是空值的记录。",
        "SELECT employee_id, last_name, job_id, commission_pct\nFROM employees\nWHERE commission_pct IS NOT NULL",
    )
    bank.add(
        "where", 2, "没有部门的员工",
        "从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `job_id`。\n只要 `department_id` 是空值的员工。",
        "SELECT employee_id, first_name, last_name, job_id\nFROM employees\nWHERE department_id IS NULL",
    )
    bank.add(
        "where", 1, "没有上司的员工",
        "从 `employees` 查出 `employee_id`, `last_name`, `job_id`。\n只要 `manager_id` 是空值的员工。",
        "SELECT employee_id, last_name, job_id\nFROM employees\nWHERE manager_id IS NULL",
    )
    bank.add(
        "where", 1, "没有经理的部门",
        "从 `departments` 查出 `department_id`, `department_name`。\n只要 `manager_id` 是空值的部门。对应讲义例 27 的思路。",
        "SELECT department_id, department_name\nFROM departments\nWHERE manager_id IS NULL",
        source="例27",
    )
    bank.add(
        "where", 2, "几个指定部门",
        "从 `employees` 查出 `employee_id`, `last_name`, `department_id`。\n部门编号在 10、20、60、90 之中。",
        "SELECT employee_id, last_name, department_id\nFROM employees\nWHERE department_id IN (10, 20, 60, 90)",
        hints=["WHERE department_id IN (10, 20, 60, 90)。", "数字列表不用引号。", "IN 和多个 OR 都可以。"],
    )
    bank.add(
        "where", 2, "欧洲、美洲或亚洲",
        "从 `regions` 查出 `region_id`, `region_name`。\n地区名称是 Europe、Americas 或 Asia。对应讲义例 24。",
        "SELECT region_id, region_name\nFROM regions\nWHERE region_name IN ('Europe', 'Americas', 'Asia')",
        source="例24",
    )
    bank.add(
        "where", 2, "排除欧洲和美洲",
        "从 `regions` 查出全部字段。\n地区名称不是 Europe，也不是 Americas。对应讲义例 26。",
        "SELECT *\nFROM regions\nWHERE region_name NOT IN ('Europe', 'Americas')",
        source="例26",
    )
    bank.add(
        "where", 1, "地区编号不是 3",
        "从 `countries` 查出 `country_id`, `country_name`, `region_id`。\n`region_id` 不等于 3。对应讲义例 21。",
        "SELECT country_id, country_name, region_id\nFROM countries\nWHERE region_id <> 3",
        source="例21",
        hints=["不等于可以写 <>，也可以写 !=。", "WHERE region_id <> 3。", "课程里的 NOT region_id = 3 也可以。"],
    )
    bank.add(
        "where", 2, "指定的销售工种",
        "从 `employees` 查出 `employee_id`, `last_name`, `job_id`, `salary`。\n工种在 SA_MAN 和 SA_REP 之中。",
        "SELECT employee_id, last_name, job_id, salary\nFROM employees\nWHERE job_id IN ('SA_MAN', 'SA_REP')",
    )
    bank.add(
        "where", 2, "不在这些部门",
        "从 `employees` 查出 `employee_id`, `last_name`, `department_id`。\n部门编号不是 50 和 80，而且部门编号不是空值。",
        "SELECT employee_id, last_name, department_id\nFROM employees\nWHERE department_id NOT IN (50, 80)",
    )
    bank.add(
        "where", 2, "地点 1700 的部门",
        "从 `departments` 查出 `department_id`, `department_name`, `location_id`。\n只要地点编号是 1700 的部门。",
        "SELECT department_id, department_name, location_id\nFROM departments\nWHERE location_id = 1700",
    )
    bank.add(
        "where", 1, "员工编号大于 200",
        "从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `hire_date`, `email`。\n员工编号大于 200。对应课堂练习 Ex4。",
        "SELECT employee_id, first_name, last_name, hire_date, email\nFROM employees\nWHERE employee_id > 200",
        source="课堂练习 Ex4",
    )
    bank.add(
        "where", 1, "名字以 K 开头",
        "从 `employees` 查出全部字段。\n`first_name` 以 K 开头。对应课堂练习 Ex5。",
        "SELECT * FROM employees WHERE first_name LIKE 'K%'",
        source="课堂练习 Ex5",
    )
    bank.add(
        "where", 2, "电话是 Kevin Mourgos",
        "从 `employees` 查出 `employee_id`, `first_name`, `last_name`, `phone_number`。\n电话号码正好是 `650.123.5234`。工作纸 11 用这个号码练习索引。",
        "SELECT employee_id, first_name, last_name, phone_number\nFROM employees\nWHERE phone_number = '650.123.5234'",
        source="工作纸 11",
    )

    sorts = [
        ("姓氏降序", "SELECT * FROM employees ORDER BY last_name DESC", "按 `last_name` 从大到小排列 `employees` 的全部字段。对应讲义例 7。", "例7"),
        ("薪金降序再按工种", "SELECT * FROM employees ORDER BY salary DESC, job_id", "查出 `employees` 全部字段。先按 `salary` 从高到低，薪金相同再按 `job_id` 从小到大。对应讲义例 8。", "例8"),
        ("入职日期升序", "SELECT employee_id, last_name, hire_date FROM employees ORDER BY hire_date, employee_id", "查出 `employee_id`, `last_name`, `hire_date`。按入职日期从早到晚，同一天再按员工编号从小到大。", ""),
        ("名字升序姓氏降序", "SELECT first_name, last_name, email, phone_number, salary FROM employees ORDER BY first_name ASC, last_name DESC", "查出 `first_name`, `last_name`, `email`, `phone_number`, `salary`。先按名字从小到大，名字相同再按姓氏从大到小。", "课堂练习 Ex2"),
        ("薪金从高到低", "SELECT first_name, last_name, email, phone_number, salary FROM employees ORDER BY salary DESC, employee_id", "查出 `first_name`, `last_name`, `email`, `phone_number`, `salary`。按薪金从高到低；薪金相同按 `employee_id` 从小到大。对应课堂练习 Ex1。", "课堂练习 Ex1"),
        ("部门再按薪金", "SELECT department_id, last_name, salary FROM employees WHERE department_id IS NOT NULL ORDER BY department_id, salary DESC", "查出有部门的员工：`department_id`, `last_name`, `salary`。先按部门编号从小到大，同一部门按薪金从高到低。", ""),
        ("国家名称升序", "SELECT country_id, country_name, region_id FROM countries ORDER BY country_name", "查出 `country_id`, `country_name`, `region_id`。按国家名称从小到大。", ""),
        ("工种最低薪降序", "SELECT job_id, job_title, min_salary FROM jobs ORDER BY min_salary DESC, job_id", "查出 `job_id`, `job_title`, `min_salary`。按最低薪金从高到低，相同则按 `job_id` 从小到大。", ""),
    ]
    for title, solution, prompt, source in sorts:
        bank.add("sort", 1 if "全部字段" in prompt or title in ("姓氏降序", "国家名称升序") else 2, title, prompt, solution, source=source)

    for n in (3, 5, 8, 10):
        bank.add(
            "sort", 2, f"薪金最高的 {n} 人",
            f"查出 `employee_id`, `last_name`, `salary`。\n按薪金从高到低，只取前 {n} 笔；薪金相同按 `employee_id` 从小到大。\n课程使用 ROWNUM 或子查询；本环境写成 ORDER BY ... LIMIT {n}。",
            f"SELECT employee_id, last_name, salary\nFROM employees\nORDER BY salary DESC, employee_id\nLIMIT {n}",
            source="例9 / ROWNUM",
            hints=[
                "先 ORDER BY，再 LIMIT。SQLite 会先排序再取前 N 笔。",
                f"LIMIT {n}。",
                "Oracle 若把 ROWNUM 和 ORDER BY 写在同一层，会先取行再排序，所以讲义改用子查询。",
            ],
        )
    bank.add(
        "sort", 2, "最早入职的 5 人",
        "查出 `employee_id`, `last_name`, `hire_date`。\n按入职日期从早到晚，只取前 5 笔；同一天按员工编号从小到大。",
        "SELECT employee_id, last_name, hire_date\nFROM employees\nORDER BY hire_date, employee_id\nLIMIT 5",
    )
    bank.add(
        "sort", 2, "姓氏最前的 6 个国家",
        "查出 `countries` 的全部字段。\n按 `country_name` 从小到大，只取前 6 笔。\n对应讲义 ROWNUM 例子。",
        "SELECT * FROM countries ORDER BY country_name LIMIT 6",
        source="ROWNUM 例子",
        hints=[
            "SELECT * FROM countries ORDER BY country_name LIMIT 6。",
            "讲义的正确 Oracle 写法是外层 WHERE ROWNUM <= 6，内层 ORDER BY。",
            "不要先 LIMIT 再排序。",
        ],
    )
    bank.add(
        "sort", 3, "名字升序的前 5 笔联络资料",
        "查出 `first_name`, `last_name`, `email`, `phone_number`, `salary`。\n先按名字从小到大，再按姓氏从大到小，只取前 5 笔。\n对应课堂练习 Ex2。课程答案使用子查询加 ROWNUM。",
        "SELECT first_name, last_name, email, phone_number, salary\nFROM employees\nORDER BY first_name ASC, last_name DESC\nLIMIT 5",
        source="课堂练习 Ex2",
    )

    bank.add(
        "select", 1, "不重复的工种代码",
        "从 `employees` 列出不重复的 `job_id`。对应讲义例 3。",
        "SELECT DISTINCT job_id FROM employees",
        source="例3",
        hints=["SELECT DISTINCT job_id FROM employees。", "DISTINCT 放在字段前面。", "不要带出其他字段，否则去重结果会变。"],
    )
    bank.add(
        "select", 1, "不重复的部门编号",
        "从 `employees` 列出不重复的 `department_id`。",
        "SELECT DISTINCT department_id FROM employees",
    )
    bank.add(
        "select", 2, "不重复的上司编号",
        "从 `employees` 列出不重复的 `manager_id`。空值如果出现，保留即可。",
        "SELECT DISTINCT manager_id FROM employees",
    )
    bank.add(
        "select", 1, "不重复的地区编号",
        "从 `countries` 列出不重复的 `region_id`。",
        "SELECT DISTINCT region_id FROM countries",
    )
    bank.add(
        "select", 1, "不重复的姓氏",
        "从 `employees` 列出不重复的 `last_name`。",
        "SELECT DISTINCT last_name FROM employees",
    )
    bank.add(
        "select", 1, "商品类别",
        "从 `products` 列出不重复的 `category`。",
        "SELECT DISTINCT category FROM products",
        setup="shop",
    )
    bank.add(
        "select", 1, "客户所在城市",
        "从 `customers` 列出不重复的 `city`。",
        "SELECT DISTINCT city FROM customers",
        setup="shop",
    )
    bank.add(
        "select", 1, "图书类别",
        "从 `books` 列出不重复的 `category`。",
        "SELECT DISTINCT category FROM books",
        setup="library",
    )

    bank.add(
        "agg", 1, "人数、最高薪、最低薪、平均薪",
        "对 `employees` 计算四件事，列名分别是 `cnt`, `max_salary`, `min_salary`, `avg_salary`。\n平均薪金保留 1 位小数。对应讲义例 28、例 29。",
        "SELECT COUNT(*) AS cnt, MAX(salary) AS max_salary, MIN(salary) AS min_salary, ROUND(AVG(salary), 1) AS avg_salary\nFROM employees",
        source="例28",
        hints=[
            "COUNT(*)、MAX(salary)、MIN(salary)、ROUND(AVG(salary), 1)。",
            "每一列都写上题目要求的别名。",
            "汇总函数会把全表收成一行。",
        ],
    )
    bank.add(
        "agg", 1, "工种有多少种",
        "统计 `jobs` 的行数，列名 `total_job_type`。对应讲义例 30。",
        "SELECT COUNT(*) AS total_job_type FROM jobs",
        source="例30",
    )
    bank.add(
        "agg", 2, "有多少人可以拿佣金",
        "统计 `commission_pct` 不是空值的人数，列名 `cnt`。\nCOUNT(字段) 会跳过空值。对应讲义例 31。",
        "SELECT COUNT(commission_pct) AS cnt FROM employees",
        source="例31",
        hints=["COUNT(commission_pct) 不会把 NULL 算进去。", "COUNT(*) 则会把所有行算进去。", "列名用 cnt。"],
    )
    bank.add(
        "agg", 2, "佣金有多少个不同比例",
        "统计不重复的 `commission_pct` 有几个，列名 `cnt`。空值不要算。对应讲义例 32。",
        "SELECT COUNT(DISTINCT commission_pct) AS cnt FROM employees",
        source="例32",
    )
    bank.add(
        "agg", 1, "最早的入职日期",
        "查出 `employees` 最早的 `hire_date`，列名 `first_hire`。对应讲义例 33。",
        "SELECT MIN(hire_date) AS first_hire FROM employees",
        source="例33",
    )
    bank.add(
        "agg", 1, "每月薪金总额",
        "计算 `employees` 的薪金总和，列名 `total_salary`。对应讲义例 34。",
        "SELECT SUM(salary) AS total_salary FROM employees",
        source="例34",
    )
    bank.add(
        "agg", 3, "按年薪估算的佣金总额",
        "佣金按年薪乘佣金比例估算：`salary * 12 * commission_pct`。\n空佣金不要参与。求出总和，列名 `commission`，保留 2 位小数。对应讲义例 35。",
        "SELECT ROUND(SUM(salary * 12 * commission_pct), 2) AS commission FROM employees",
        source="例35",
        hints=[
            "SUM 会自动跳过计算结果为 NULL 的行。",
            "ROUND(SUM(salary * 12 * commission_pct), 2)。",
            "列名 commission。",
        ],
    )
    bank.add(
        "agg", 2, "薪金不低于 12000 的人数",
        "统计薪金大于或等于 12000 的人数，列名 `salary_over_12000`。\n对应课堂练习 Ex6。",
        "SELECT COUNT(*) AS salary_over_12000 FROM employees WHERE salary >= 12000",
        source="课堂练习 Ex6",
    )
    for job, label in (("IT_PROG", "程序员"), ("SA_REP", "销售代表"), ("SH_CLERK", "送货文员"), ("PU_CLERK", "采购文员")):
        bank.add(
            "agg", 2, f"{label}的人数和薪金总和",
            f"只统计工种 `{job}`。\n列名：`cnt` 是人数，`total_salary` 是薪金总和。",
            f"SELECT COUNT(*) AS cnt, SUM(salary) AS total_salary\nFROM employees\nWHERE job_id = '{job}'",
        )
    bank.add(
        "agg", 2, "部门 80 的平均薪金",
        "只看部门 80。求出平均薪金，保留 2 位小数，列名 `avg_salary`。",
        "SELECT ROUND(AVG(salary), 2) AS avg_salary FROM employees WHERE department_id = 80",
    )
    bank.add(
        "agg", 1, "商品库存总量",
        "统计 `products` 的 `stock` 总和，列名 `total_stock`。",
        "SELECT SUM(stock) AS total_stock FROM products",
        setup="shop",
    )
    bank.add(
        "agg", 1, "未归还的借阅",
        "统计 `loans` 里 `return_date` 是空值的笔数，列名 `cnt`。",
        "SELECT COUNT(*) AS cnt FROM loans WHERE return_date IS NULL",
        setup="library",
    )
    bank.add(
        "agg", 2, "已付款订单数",
        "统计 `orders` 中状态是 PAID 或 SHIPPED 的订单数，列名 `cnt`。",
        "SELECT COUNT(*) AS cnt FROM orders WHERE status IN ('PAID', 'SHIPPED')",
        setup="shop",
    )

    bank.add(
        "group", 2, "每个部门的薪金概况",
        "按 `department_id` 分组。\n显示 `department_id`, `max_salary`, `min_salary`, `avg_salary`。\n平均薪金保留 1 位小数。不要把没有部门的员工算进去。\n按部门编号从小到大。对应讲义例 36。",
        """SELECT department_id,
       MAX(salary) AS max_salary,
       MIN(salary) AS min_salary,
       ROUND(AVG(salary), 1) AS avg_salary
FROM employees
WHERE department_id IS NOT NULL
GROUP BY department_id
ORDER BY department_id""",
        source="例36",
        hints=[
            "SELECT 里的普通字段必须出现在 GROUP BY。",
            "WHERE 先去掉空部门，再 GROUP BY department_id。",
            "ORDER BY department_id。",
        ],
    )
    bank.add(
        "group", 2, "每个工种的人数",
        "按 `job_id` 统计人数，列名 `cnt`。按 `job_id` 从小到大。",
        "SELECT job_id, COUNT(*) AS cnt FROM employees GROUP BY job_id ORDER BY job_id",
    )
    bank.add(
        "group", 3, "部门加工种的薪金总和",
        "只看部门编号大于 30 的员工。\n按 `department_id` 和 `job_id` 分组，显示这两列和薪金总和 `total_salary`。\n按部门编号、工种代码从小到大。对应讲义例 38。",
        """SELECT department_id, job_id, SUM(salary) AS total_salary
FROM employees
WHERE department_id > 30
GROUP BY department_id, job_id
ORDER BY department_id, job_id""",
        source="例38",
    )
    bank.add(
        "group", 2, "每个地区有多少国家",
        "按 `region_id` 统计 `countries` 的国家数，列名 `country_count`。\n按 `region_id` 从小到大。对应课堂练习 Ex7。",
        "SELECT region_id, COUNT(country_name) AS country_count\nFROM countries\nGROUP BY region_id\nORDER BY region_id",
        source="课堂练习 Ex7",
    )
    bank.add(
        "group", 3, "人数不少于 5 的部门",
        "统计每个有部门编号的部门有多少员工，列名 `cnt`。\n只显示人数大于或等于 5 的部门。按 `department_id` 从小到大。",
        """SELECT department_id, COUNT(*) AS cnt
FROM employees
WHERE department_id IS NOT NULL
GROUP BY department_id
HAVING COUNT(*) >= 5
ORDER BY department_id""",
        hints=["分组之后的条件写 HAVING，不写 WHERE。", "HAVING COUNT(*) >= 5。", "WHERE 用来先去掉空部门。"],
    )
    bank.add(
        "group", 3, "平均薪金不低于 8000 的工种",
        "按 `job_id` 计算平均薪金，保留 2 位小数，列名 `avg_salary`。\n只显示平均薪金大于或等于 8000 的工种。按 `job_id` 从小到大。",
        """SELECT job_id, ROUND(AVG(salary), 2) AS avg_salary
FROM employees
GROUP BY job_id
HAVING AVG(salary) >= 8000
ORDER BY job_id""",
    )
    bank.add(
        "group", 2, "每个城市的客户数",
        "按 `customers.city` 统计客户数，列名 `cnt`。按城市名称从小到大。",
        "SELECT city, COUNT(*) AS cnt FROM customers GROUP BY city ORDER BY city",
        setup="shop",
    )
    bank.add(
        "group", 2, "每个类别的图书册数",
        "按 `books.category` 统计库存 `stock` 的总和，列名 `total_stock`。按类别从小到大。",
        "SELECT category, SUM(stock) AS total_stock FROM books GROUP BY category ORDER BY category",
        setup="library",
    )
    bank.add(
        "group", 3, "每个会员借了多少本",
        "按 `member_id` 统计 `loans` 的笔数，列名 `cnt`。按会员编号从小到大。",
        "SELECT member_id, COUNT(*) AS cnt FROM loans GROUP BY member_id ORDER BY member_id",
        setup="library",
    )
    bank.add(
        "group", 3, "订单状态各有多少张",
        "按 `orders.status` 统计订单数，列名 `cnt`。按状态名称从小到大。",
        "SELECT status, COUNT(*) AS cnt FROM orders GROUP BY status ORDER BY status",
        setup="shop",
    )
    for minimum in (3, 4, 6):
        bank.add(
            "group", 3, f"至少 {minimum} 人的工种",
            f"按 `job_id` 统计人数，列名 `cnt`。只保留人数大于或等于 {minimum} 的工种。按 `job_id` 从小到大。",
            f"SELECT job_id, COUNT(*) AS cnt FROM employees GROUP BY job_id HAVING COUNT(*) >= {minimum} ORDER BY job_id",
        )
    bank.add(
        "group", 3, "高薪部门",
        "按部门统计薪金总和，列名 `total_salary`。\n忽略没有部门的员工。只显示总和大于 40000 的部门。按部门编号从小到大。",
        """SELECT department_id, SUM(salary) AS total_salary
FROM employees
WHERE department_id IS NOT NULL
GROUP BY department_id
HAVING SUM(salary) > 40000
ORDER BY department_id""",
    )

    bank.add(
        "join", 2, "员工和部门名称",
        "查出 `employee_id`, `first_name`, `last_name`, `department_name`, `phone_number`。\n用部门编号把 `employees` 和 `departments` 连起来。没有部门的员工不要出现。\n按 `employee_id` 从小到大。对应讲义例 4 和课堂练习 Ex8。",
        """SELECT e.employee_id, e.first_name, e.last_name, d.department_name, e.phone_number
FROM employees e
INNER JOIN departments d ON e.department_id = d.department_id
ORDER BY e.employee_id""",
        source="例4 / Ex8",
        hints=[
            "INNER JOIN departments ON employees.department_id = departments.department_id。",
            "课程的旧式写法是 FROM employees, departments WHERE 两边的部门编号相等。",
            "没有写连接条件会产生笛卡尔积，行数会变得很大。",
        ],
    )
    bank.add(
        "join", 2, "员工和工种名称",
        "查出 `employee_id`, `last_name`, `job_id`, `job_title`。\n连接 `employees` 和 `jobs`。按 `employee_id` 从小到大。",
        """SELECT e.employee_id, e.last_name, e.job_id, j.job_title
FROM employees e
INNER JOIN jobs j ON e.job_id = j.job_id
ORDER BY e.employee_id""",
    )
    bank.add(
        "join", 3, "姓名、工种与部门",
        "查出 `employee_id`, `last_name`, `job_title`, `department_name`。\n三张表：`employees`、`jobs`、`departments`。没有部门的员工不要出现。\n按 `employee_id` 从小到大。",
        """SELECT e.employee_id, e.last_name, j.job_title, d.department_name
FROM employees e
INNER JOIN jobs j ON e.job_id = j.job_id
INNER JOIN departments d ON e.department_id = d.department_id
ORDER BY e.employee_id""",
    )
    bank.add(
        "join", 3, "各部门薪金概况含名称",
        "连接员工和部门。按 `department_name` 分组。\n显示部门名称、最高薪、最低薪、平均薪（1 位小数），列名 `max_salary`, `min_salary`, `avg_salary`。\n按部门名称从小到大。对应讲义例 37。",
        """SELECT d.department_name,
       MAX(e.salary) AS max_salary,
       MIN(e.salary) AS min_salary,
       ROUND(AVG(e.salary), 1) AS avg_salary
FROM employees e
INNER JOIN departments d ON e.department_id = d.department_id
GROUP BY d.department_name
ORDER BY d.department_name""",
        source="例37",
    )
    bank.add(
        "join", 2, "国家与地区名称",
        "查出 `country_id`, `country_name`, `region_name`。\n连接 `countries` 和 `regions`。按国家名称从小到大。",
        """SELECT c.country_id, c.country_name, r.region_name
FROM countries c
INNER JOIN regions r ON c.region_id = r.region_id
ORDER BY c.country_name""",
    )
    bank.add(
        "join", 3, "找出没有部门的员工",
        "用左连接找出 `department_id` 对不上任何部门的员工。\n显示 `employee_id`, `last_name`, `department_name`。部门名称会是空值。\n按 `employee_id` 从小到大。",
        """SELECT e.employee_id, e.last_name, d.department_name
FROM employees e
LEFT JOIN departments d ON e.department_id = d.department_id
WHERE d.department_id IS NULL
ORDER BY e.employee_id""",
        hints=[
            "LEFT JOIN 会保留左表没有匹配到的行。",
            "连接后再用 WHERE d.department_id IS NULL 留下对不上的员工。",
            "内连接会把这些人排除掉。",
        ],
    )
    bank.add(
        "join", 2, "亚洲国家",
        "查出 `country_name`。只要地区名称是 Asia。按国家名称从小到大。",
        """SELECT c.country_name
FROM countries c
INNER JOIN regions r ON c.region_id = r.region_id
WHERE r.region_name = 'Asia'
ORDER BY c.country_name""",
    )
    bank.add(
        "join", 2, "订单和客户",
        "查出 `order_id`, `order_date`, `status`, `first_name`, `last_name`。\n连接 `orders` 和 `customers`。按 `order_id` 从小到大。",
        """SELECT o.order_id, o.order_date, o.status, c.first_name, c.last_name
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
ORDER BY o.order_id""",
        setup="shop",
    )
    bank.add(
        "join", 3, "订单明细含商品名",
        "查出 `item_id`, `order_id`, `product_name`, `qty`, `unit_price`。\n连接 `order_items` 和 `products`。按 `item_id` 从小到大。",
        """SELECT oi.item_id, oi.order_id, p.product_name, oi.qty, oi.unit_price
FROM order_items oi
INNER JOIN products p ON oi.product_id = p.product_id
ORDER BY oi.item_id""",
        setup="shop",
    )
    bank.add(
        "join", 3, "有效订单的各类营业额",
        "连接订单明细、商品和订单。\n不要把状态为 CANCELLED 的订单算进去。\n按商品 `category` 汇总 `qty * unit_price`，保留 2 位小数，列名 `revenue`。\n按类别从小到大。",
        """SELECT p.category, ROUND(SUM(oi.qty * oi.unit_price), 2) AS revenue
FROM order_items oi
INNER JOIN products p ON oi.product_id = p.product_id
INNER JOIN orders o ON oi.order_id = o.order_id
WHERE o.status <> 'CANCELLED'
GROUP BY p.category
ORDER BY p.category""",
        setup="shop",
    )
    bank.add(
        "join", 2, "借阅记录含书名",
        "查出 `loan_id`, `title`, `member_name`, `loan_date`, `return_date`。\n连接 `loans`、`books`、`members`。按 `loan_id` 从小到大。",
        """SELECT l.loan_id, b.title, m.member_name, l.loan_date, l.return_date
FROM loans l
INNER JOIN books b ON l.book_id = b.book_id
INNER JOIN members m ON l.member_id = m.member_id
ORDER BY l.loan_id""",
        setup="library",
    )
    bank.add(
        "join", 2, "尚未归还的书",
        "查出还没归还的借阅：`loan_id`, `title`, `member_name`, `loan_date`。\n`return_date` 是空值。按 `loan_id` 从小到大。",
        """SELECT l.loan_id, b.title, m.member_name, l.loan_date
FROM loans l
INNER JOIN books b ON l.book_id = b.book_id
INNER JOIN members m ON l.member_id = m.member_id
WHERE l.return_date IS NULL
ORDER BY l.loan_id""",
        setup="library",
    )
    bank.add(
        "join", 3, "学生和课程名称",
        "查出 `student_id`, `student_name`, `course_name`, `telephone`。\n连接 `student` 和 `course`。按 `student_id` 从小到大。",
        """SELECT s.student_id, s.student_name, c.course_name, s.telephone
FROM student s
INNER JOIN course c ON s.course_code = c.course_code
ORDER BY s.student_id""",
        setup="school",
    )
    bank.add(
        "join", 2, "香港客户的订单",
        "查出住在 Hong Kong 的客户订单。\n字段：`order_id`, `order_date`, `status`, `first_name`, `last_name`。\n按 `order_id` 从小到大。",
        """SELECT o.order_id, o.order_date, o.status, c.first_name, c.last_name
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
WHERE c.city = 'Hong Kong'
ORDER BY o.order_id""",
        setup="shop",
    )

    bank.add(
        "sub", 3, "薪金高于全公司平均",
        "查出 `employee_id`, `last_name`, `salary`。\n薪金要高于全体员工的平均薪金。按薪金从高到低，再按员工编号从小到大。",
        """SELECT employee_id, last_name, salary
FROM employees
WHERE salary > (SELECT AVG(salary) FROM employees)
ORDER BY salary DESC, employee_id""",
        hints=["WHERE salary > (SELECT AVG(salary) FROM employees)。", "子查询放在括号里。", "排序写在外层。"],
    )
    bank.add(
        "sub", 2, "薪金等于全公司最高",
        "查出 `employee_id`, `last_name`, `salary`。薪金等于全表最高薪金。",
        """SELECT employee_id, last_name, salary
FROM employees
WHERE salary = (SELECT MAX(salary) FROM employees)""",
    )
    bank.add(
        "sub", 3, "地点 1700 的员工",
        "查出 `employee_id`, `last_name`, `department_id`。\n这些员工的部门，地点编号是 1700。\n用子查询完成，按 `employee_id` 从小到大。",
        """SELECT employee_id, last_name, department_id
FROM employees
WHERE department_id IN (
  SELECT department_id FROM departments WHERE location_id = 1700
)
ORDER BY employee_id""",
    )
    bank.add(
        "sub", 3, "哪些人是上司",
        "查出出现在别人 `manager_id` 里的员工。\n显示 `employee_id`, `first_name`, `last_name`。按 `employee_id` 从小到大。",
        """SELECT employee_id, first_name, last_name
FROM employees
WHERE employee_id IN (
  SELECT manager_id FROM employees WHERE manager_id IS NOT NULL
)
ORDER BY employee_id""",
    )
    bank.add(
        "sub", 2, "还没有员工的工种",
        "从 `jobs` 找出没有任何员工担任的工种。\n显示 `job_id`, `job_title`。按 `job_id` 从小到大。",
        """SELECT job_id, job_title
FROM jobs
WHERE job_id NOT IN (
  SELECT job_id FROM employees WHERE job_id IS NOT NULL
)
ORDER BY job_id""",
    )
    bank.add(
        "sub", 3, "没有员工的部门",
        "列出没有任何员工的部门。显示 `department_id`, `department_name`。\n用 NOT EXISTS。按部门编号从小到大。",
        """SELECT d.department_id, d.department_name
FROM departments d
WHERE NOT EXISTS (
  SELECT 1 FROM employees e WHERE e.department_id = d.department_id
)
ORDER BY d.department_id""",
        hints=["NOT EXISTS (SELECT 1 FROM employees e WHERE e.department_id = d.department_id)。", "相关子查询要用外层的部门编号。", "不要改用会漏掉 NULL 的错误比较。"],
    )
    bank.add(
        "sub", 3, "薪金高于本部门平均",
        "查出薪金高于自己所在部门平均薪金的员工。\n没有部门的员工不用考虑。\n显示 `employee_id`, `last_name`, `department_id`, `salary`。按 `employee_id` 从小到大。",
        """SELECT e.employee_id, e.last_name, e.department_id, e.salary
FROM employees e
WHERE e.department_id IS NOT NULL
  AND e.salary > (
    SELECT AVG(e2.salary) FROM employees e2 WHERE e2.department_id = e.department_id
  )
ORDER BY e.employee_id""",
    )
    bank.add(
        "sub", 2, "最低薪金的工种",
        "从 `jobs` 找出 `min_salary` 等于全表最小的 `min_salary` 的工种。\n显示 `job_id`, `job_title`, `min_salary`。",
        """SELECT job_id, job_title, min_salary
FROM jobs
WHERE min_salary = (SELECT MIN(min_salary) FROM jobs)""",
    )
    bank.add(
        "sub", 3, "买过电子产品的客户",
        "查出至少买过一件 Electronics 的客户。\n取消的订单不要算。\n显示 `customer_id`, `first_name`, `last_name`。按 `customer_id` 从小到大。",
        """SELECT customer_id, first_name, last_name
FROM customers
WHERE customer_id IN (
  SELECT o.customer_id
  FROM orders o
  INNER JOIN order_items oi ON o.order_id = oi.order_id
  INNER JOIN products p ON oi.product_id = p.product_id
  WHERE p.category = 'Electronics' AND o.status <> 'CANCELLED'
)
ORDER BY customer_id""",
        setup="shop",
    )
    bank.add(
        "sub", 2, "价格高于平均的商品",
        "查出 `product_id`, `product_name`, `price`。价格高于全部商品的平均价格。按 `product_id` 从小到大。",
        """SELECT product_id, product_name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products)
ORDER BY product_id""",
        setup="shop",
    )
    bank.add(
        "sub", 2, "比所有 Web 类更贵的书",
        "查出单价高于所有 Web 类图书的书。\n显示 `book_id`, `title`, `category`, `price`。按 `book_id` 从小到大。\n可以写成大于子查询里的最高价。",
        """SELECT book_id, title, category, price
FROM books
WHERE price > (SELECT MAX(price) FROM books WHERE category = 'Web')
ORDER BY book_id""",
        setup="library",
    )
    bank.add(
        "sub", 3, "借了未还书的会员",
        "查出有未归还借阅的会员。显示 `member_id`, `member_name`。按 `member_id` 从小到大。",
        """SELECT member_id, member_name
FROM members
WHERE member_id IN (
  SELECT member_id FROM loans WHERE return_date IS NULL
)
ORDER BY member_id""",
        setup="library",
    )
    con.close()


def add_dml_and_ddl(bank):
    bank.add(
        "insert", 1, "新增部门 999",
        "向 `departments` 新增一行。\n`department_id` 是 999，`department_name` 是 Public Affairs，`manager_id` 是空值，`location_id` 是 2700。\n对应讲义例 39。指定列名再写 VALUES。",
        """INSERT INTO departments (department_id, department_name, manager_id, location_id)
VALUES (999, 'Public Affairs', NULL, 2700)""",
        mode="state",
        source="例39",
        hints=[
            "INSERT INTO departments (列名...) VALUES (...)。",
            "字符串用英文单引号，空值写 NULL。",
            "没有给出的列会变成 NULL；本题四个列都要写。",
        ],
    )
    bank.add(
        "insert", 1, "新增部门 888",
        "向 `departments` 新增部门 888，名称 Research，经理编号 100，地点 1700。",
        """INSERT INTO departments (department_id, department_name, manager_id, location_id)
VALUES (888, 'Research', 100, 1700)""",
        mode="state",
        source="例40",
    )
    bank.add(
        "insert", 2, "新增员工 Peter Pan",
        "向 `employees` 新增一笔，列顺序与资料表一致，可以不写列名。\n值依次是：99, Peter, Pan, PPAN, 99887766, 2018-08-01, IT_PROG, 18500, 空佣金, 上司 103, 部门 60。\n对应讲义例 41。",
        """INSERT INTO employees
VALUES (99, 'Peter', 'Pan', 'PPAN', '99887766', '2018-08-01', 'IT_PROG', 18500, NULL, 103, 60)""",
        mode="state",
        source="例41",
        hints=[
            "不写列名时，VALUES 的顺序必须和建表顺序完全一样。",
            "共 11 个值，佣金位置写 NULL。",
            "工种 IT_PROG 和部门 60 必须已经存在，否则外键会报错。",
        ],
    )
    bank.add(
        "insert", 2, "新增员工 Mary Ann",
        "向 `employees` 新增：88, Mary, Ann, MANN, 66778899, 2018-09-01, IT_PROG, 18500, 空佣金, 上司 103, 部门 60。\n请写出列名。课程例 42 的入职日期使用 SYSDATE；本题使用固定日期，避免答案每天变化。",
        """INSERT INTO employees (
  employee_id, first_name, last_name, email, phone_number,
  hire_date, job_id, salary, commission_pct, manager_id, department_id
) VALUES (
  88, 'Mary', 'Ann', 'MANN', '66778899', '2018-09-01', 'IT_PROG', 18500, NULL, 103, 60
)""",
        mode="state",
        source="例42",
    )
    people = [
        (91, "Tom", "Lee", "TLEE", "51110001", "2019-01-15", "IT_PROG", 7000, None, 103, 60),
        (92, "May", "Chan", "MCHAN", "51110002", "2019-02-01", "FI_ACCOUNT", 7600, None, 108, 100),
        (93, "Sam", "Ng", "SNG", "51110003", "2019-03-12", "PU_CLERK", 3000, None, 114, 30),
        (94, "Ivy", "Lam", "ILAM", "51110004", "2019-04-20", "MK_REP", 6200, None, 201, 20),
        (95, "Ron", "Ho", "RHO", "51110005", "2019-05-05", "SH_CLERK", 3300, None, 120, 50),
        (96, "Sue", "Ma", "SMA", "51110006", "2019-06-18", "HR_REP", 6400, None, 101, 40),
    ]
    for row in people:
        bank.add(
            "insert", 1, f"新增员工 {row[1]} {row[2]}",
            f"向 `employees` 插入一名员工。请写出列名。\n"
            f"`employee_id` {row[0]}，名 {row[1]}，姓 {row[2]}，邮箱 {row[3]}，电话 {row[4]}，\n"
            f"入职 {row[5]}，工种 {row[6]}，薪金 {row[7]}，佣金空值，上司 {row[9]}，部门 {row[10]}。",
            f"""INSERT INTO employees (
  employee_id, first_name, last_name, email, phone_number,
  hire_date, job_id, salary, commission_pct, manager_id, department_id
) VALUES ({row[0]}, '{row[1]}', '{row[2]}', '{row[3]}', '{row[4]}', '{row[5]}', '{row[6]}', {row[7]}, NULL, {row[9]}, {row[10]})""",
            mode="state",
        )
    departments = [
        (321, "Training", 100, 1800),
        (322, "Quality", 103, 1400),
        (323, "Legal", None, 1700),
        (324, "Audit", 205, 1700),
    ]
    for dep, name, manager, loc in departments:
        manager_sql = "NULL" if manager is None else str(manager)
        bank.add(
            "insert", 1, f"新增部门 {name}",
            f"向 `departments` 新增部门 {dep}，名称 {name}，经理编号 {manager_sql}，地点 {loc}。",
            f"INSERT INTO departments (department_id, department_name, manager_id, location_id)\nVALUES ({dep}, '{name}', {manager_sql}, {loc})",
            mode="state",
        )
    bank.add(
        "insert", 2, "新增两个工种",
        "向 `jobs` 一次插入两行。\nIT_ANALYST / IT Analyst / 最低 4000 / 最高 9000。\nSA_INTERN / Sales Intern / 最低 2500 / 最高 4000。",
        """INSERT INTO jobs (job_id, job_title, min_salary, max_salary) VALUES
('IT_ANALYST', 'IT Analyst', 4000, 9000),
('SA_INTERN', 'Sales Intern', 2500, 4000)""",
        mode="state",
        hints=["INSERT 可以在 VALUES 后面写多组括号，组与组用逗号分开。", "工种代码不能和现有主键重复。", "两行都要包含四个字段。"],
    )
    bank.add(
        "insert", 2, "把编号大于 200 的员工复制出去",
        "先建立空资料表 `emps`，结构与 `employees` 当前查询结果相同。\n再把 `employee_id` 大于 200 的员工复制进去。\n对应讲义例 43。课程用 `WHERE employee_id > 9999` 复制空结构，再用 INSERT SELECT 复制数据。",
        """CREATE TABLE emps AS
SELECT * FROM employees WHERE employee_id > 9999;
INSERT INTO emps
SELECT * FROM employees WHERE employee_id > 200""",
        mode="state",
        source="例43",
        hints=[
            "CREATE TABLE emps AS SELECT * FROM employees WHERE employee_id > 9999。",
            "这个条件没有人符合，所以新表是空的，但有字段。",
            "然后 INSERT INTO emps SELECT * FROM employees WHERE employee_id > 200。",
        ],
    )
    bank.add(
        "insert", 2, "复制 IT 部门员工",
        "资料表 `emps` 已经建好，目前没有数据，字段和 `employees` 相同。\n把工种为 IT_PROG 的员工全部复制进去。",
        "INSERT INTO emps SELECT * FROM employees WHERE job_id = 'IT_PROG'",
        setup="hr",
        extra="CREATE TABLE emps AS SELECT * FROM employees WHERE 1 = 0;",
        mode="state",
    )
    bank.add(
        "insert", 1, "新增客户",
        "向 `customers` 新增客户 9，名 Iris，姓 Poon，城市 Hong Kong，电话 55510009。",
        """INSERT INTO customers (customer_id, first_name, last_name, city, phone)
VALUES (9, 'Iris', 'Poon', 'Hong Kong', '55510009')""",
        setup="shop",
        mode="state",
    )
    bank.add(
        "insert", 2, "新增一张订单和明细",
        "新增订单 11：客户 3，日期 2024-05-01，状态 NEW。\n再新增明细 14：这张订单，商品 2，数量 2，单价 6。",
        """INSERT INTO orders (order_id, customer_id, order_date, status)
VALUES (11, 3, '2024-05-01', 'NEW');
INSERT INTO order_items (item_id, order_id, product_id, qty, unit_price)
VALUES (14, 11, 2, 2, 6)""",
        setup="shop",
        mode="state",
        hints=["先插入 orders，再插入 order_items。", "明细的 order_id 必须是已经存在的订单，否则外键失败。", "可以写两条语句，用分号分开。"],
    )
    bank.add(
        "insert", 1, "新书入库",
        "向 `books` 新增图书 11，书名 SQL Drill，作者 Kim Lo，类别 Database，价格 300，库存 8。",
        """INSERT INTO books (book_id, title, author, category, price, stock)
VALUES (11, 'SQL Drill', 'Kim Lo', 'Database', 300, 8)""",
        setup="library",
        mode="state",
    )
    bank.add(
        "insert", 1, "新增旅行团",
        "向 `tour` 新增 TI006，团名 Go Macau，出发日 2024-08-01，日数 2，目的地 Macau，附加费 N，团费 1200。",
        """INSERT INTO tour (tour_id, tour_name, start_date, no_of_days, destination, extra_fee, tour_fee)
VALUES ('TI006', 'Go Macau', '2024-08-01', 2, 'Macau', 'N', 1200)""",
        setup="tour",
        mode="state",
        source="IA Revision",
    )
    bank.add(
        "insert", 2, "注册新学生",
        "向 `student` 新增 S006，姓名 Felix Or，课程 IT103，性别 M，入学 2024-09-06，电话 90001006，学历 F5。",
        """INSERT INTO student (student_id, student_name, course_code, gender, join_date, telephone, education)
VALUES ('S006', 'Felix Or', 'IT103', 'M', '2024-09-06', '90001006', 'F5')""",
        setup="school",
        mode="state",
        hints=["course_code 必须是 course 表里已有的课程。", "telephone 不能和现有学生重复。", "education 不可为空。"],
    )
    bank.add(
        "insert", 1, "新增在职员工记录",
        "向 `emps` 新增员工 4，姓名 Dan Ng，报到日 2024-04-02。状态使用默认值，不要在 INSERT 里写 status。简历留空。",
        """INSERT INTO emps (employee_id, employee_name, report_date)
VALUES (4, 'Dan Ng', '2024-04-02')""",
        setup="staff",
        mode="state",
        hints=["没写的 status 会使用默认值 ACTIVE。", "只列出要提供的三列。", "如果把全部列都写上，又在 status 位置放 NULL，默认值不会生效。"],
    )
    bank.add(
        "insert", 2, "用查询新增高价商品的促销表",
        "建立资料表 `premium`，放入 `products` 中价格大于或等于 100 的商品的 `product_id`, `product_name`, `price`。",
        """CREATE TABLE premium AS
SELECT product_id, product_name, price
FROM products
WHERE price >= 100""",
        setup="shop",
        mode="state",
    )

    bank.add(
        "update", 2, "程序员加薪一成",
        "把工种 IT_PROG 的 `salary` 提高 10%，使用 `salary = salary * 1.1`。\n其他员工不要改。对应讲义例 45。",
        "UPDATE employees SET salary = salary * 1.1 WHERE job_id = 'IT_PROG'",
        mode="state",
        source="例45",
        hints=[
            "UPDATE employees SET salary = salary * 1.1 WHERE job_id = 'IT_PROG'。",
            "没有 WHERE 会把全表薪金都改掉。",
            "乘 1.1 就是加 10%。",
        ],
    )
    bank.add(
        "update", 1, "指定部门的经理",
        "部门 999 已经存在。把它的 `manager_id` 改为 200。对应讲义例 44。",
        "UPDATE departments SET manager_id = 200 WHERE department_id = 999",
        extra="INSERT INTO departments (department_id, department_name, manager_id, location_id) VALUES (999, 'Public Affairs', NULL, 2700);",
        mode="state",
        source="例44",
    )
    updates = [
        ("把 105 号薪金改为 5200", "UPDATE employees SET salary = 5200 WHERE employee_id = 105", "把员工 105 的薪金改为 5200。"),
        ("把 182 号调去部门 60", "UPDATE employees SET department_id = 60, job_id = 'SH_CLERK' WHERE employee_id = 182", "员工 182 仍做 SH_CLERK，部门改为 60。只改部门编号。"),
        ("清空 204 的上司", "UPDATE employees SET manager_id = NULL WHERE employee_id = 204", "把员工 204 的 `manager_id` 改为空值。"),
        ("修改邮箱", "UPDATE employees SET email = 'DAUSTIN2' WHERE employee_id = 105", "把员工 105 的邮箱改为 DAUSTIN2。"),
        ("采购文员统一底薪", "UPDATE employees SET salary = 3000 WHERE job_id = 'PU_CLERK' AND salary < 3000", "工种 PU_CLERK 且薪金低于 3000 的员工，薪金改为 3000。"),
    ]
    # Fix the second prompt/solution mismatch - I need department only
    updates[1] = (
        "把 182 号调去部门 60",
        "UPDATE employees SET department_id = 60 WHERE employee_id = 182",
        "把员工 182 的部门改为 60。工种不要改。",
    )
    for title, solution, prompt in updates:
        bank.add("update", 1 if "员工" in prompt else 2, title, prompt, solution, mode="state")
    bank.add(
        "update", 2, "销售代表佣金加 0.05",
        "工种 SA_REP 且佣金不是空值的员工，`commission_pct` 增加 0.05。",
        "UPDATE employees SET commission_pct = commission_pct + 0.05 WHERE job_id = 'SA_REP' AND commission_pct IS NOT NULL",
        mode="state",
    )
    bank.add(
        "update", 2, "台湾团费改为 3800",
        "把旅行团 TI002 的 `tour_fee` 改为 3800。对应复习资料。",
        "UPDATE tour SET tour_fee = 3800 WHERE tour_id = 'TI002'",
        setup="tour",
        mode="state",
        source="IA Revision",
    )
    bank.add(
        "update", 1, "韩国团增加一天",
        "把 TI003 的 `no_of_days` 改为 7。",
        "UPDATE tour SET no_of_days = 7 WHERE tour_id = 'TI003'",
        setup="tour",
        mode="state",
    )
    bank.add(
        "update", 2, "文具加价 2 元",
        "类别 Stationery 的商品，`price` 全部加 2。",
        "UPDATE products SET price = price + 2 WHERE category = 'Stationery'",
        setup="shop",
        mode="state",
    )
    bank.add(
        "update", 2, "键盘补货",
        "把商品 Keyboard 的库存加 10。",
        "UPDATE products SET stock = stock + 10 WHERE product_name = 'Keyboard'",
        setup="shop",
        mode="state",
    )
    bank.add(
        "update", 1, "取消一张新订单",
        "把订单 8 的状态改为 CANCELLED。",
        "UPDATE orders SET status = 'CANCELLED' WHERE order_id = 8",
        setup="shop",
        mode="state",
    )
    bank.add(
        "update", 2, "归还一本未还的书",
        "借阅编号 2 的 `return_date` 改为 2024-02-18。",
        "UPDATE loans SET return_date = '2024-02-18' WHERE loan_id = 2",
        setup="library",
        mode="state",
    )
    bank.add(
        "update", 2, "九龙会员改电话城市",
        "把会员 Amy Tsang 的城市改为 Hong Kong。",
        "UPDATE members SET city = 'Hong Kong' WHERE member_name = 'Amy Tsang'",
        setup="library",
        mode="state",
    )
    bank.add(
        "update", 1, "学生更换电话",
        "把学生 S003 的电话改为 90001999。",
        "UPDATE student SET telephone = '90001999' WHERE student_id = 'S003'",
        setup="school",
        mode="state",
    )
    bank.add(
        "update", 2, "Web 课程学分改为 15",
        "把课程 IT102 的 `credit_pt` 改为 15。",
        "UPDATE course SET credit_pt = 15 WHERE course_code = 'IT102'",
        setup="school",
        mode="state",
    )
    bank.add(
        "update", 1, "请假员工改为在职",
        "把 `emps` 中状态为 LEAVE 的记录改为 ACTIVE。",
        "UPDATE emps SET status = 'ACTIVE' WHERE status = 'LEAVE'",
        setup="staff",
        mode="state",
    )
    bank.add(
        "update", 2, "修改地点编号",
        "把 `location_id` 为 1800 的部门改成 1900。\n必须写 WHERE。漏掉 WHERE 会把每一个部门都改掉。",
        "UPDATE departments SET location_id = 1900 WHERE location_id = 1800",
        mode="state",
        hints=["一定要写 WHERE location_id = 1800。", "SET location_id = 1900。", "漏掉 WHERE 会修改每一个部门。"],
    )
    bank.add(
        "update", 2, "两个字段一起改",
        "员工 202 的电话改为 603.123.7777，薪金改为 6500。一条 UPDATE 完成。",
        "UPDATE employees SET phone_number = '603.123.7777', salary = 6500 WHERE employee_id = 202",
        mode="state",
        hints=["SET 里两个赋值用逗号分开。", "WHERE employee_id = 202。", "电话是字符串。"],
    )
    bank.add(
        "update", 3, "用其他表的值更新部门名称",
        "把部门 60 的名称改为工种 IT_PROG 的 `job_title`。\n可以用标量子查询。",
        """UPDATE departments
SET department_name = (SELECT job_title FROM jobs WHERE job_id = 'IT_PROG')
WHERE department_id = 60""",
        mode="state",
    )

    bank.add(
        "delete", 1, "删除部门 999",
        "部门 999 已经存在，而且没有员工。删除这一行。对应讲义例 47。",
        "DELETE FROM departments WHERE department_id = 999",
        extra="INSERT INTO departments (department_id, department_name, manager_id, location_id) VALUES (999, 'Public Affairs', 200, 2700);",
        mode="state",
        source="例47",
        hints=["DELETE FROM departments WHERE department_id = 999。", "不要写成 DELETE departments，本环境需要 FROM。", "如果部门下面还有员工，外键会阻止删除。"],
    )
    bank.add(
        "delete", 2, "删除没有员工的部门 Payroll",
        "删除 `department_id` 为 270 的部门。这个部门没有员工。",
        "DELETE FROM departments WHERE department_id = 270",
        mode="state",
    )
    bank.add(
        "delete", 1, "删除员工 182",
        "删除 `employee_id` 为 182 的员工。",
        "DELETE FROM employees WHERE employee_id = 182",
        mode="state",
    )
    bank.add(
        "delete", 2, "删除薪金低于 2600 的送货文员",
        "删除工种 SH_CLERK 且薪金低于 2600 的员工。",
        "DELETE FROM employees WHERE job_id = 'SH_CLERK' AND salary < 2600",
        mode="state",
    )
    bank.add(
        "delete", 2, "删除还没有员工的实习工种",
        "删除 `jobs` 中 `job_id` 为 IT_INTERN 的工种。没有员工使用它。",
        "DELETE FROM jobs WHERE job_id = 'IT_INTERN'",
        mode="state",
    )
    bank.add(
        "delete", 3, "清空复制表",
        "`emps` 是员工表的一份副本。删除 `emps` 里的全部记录，但不要删除 `employees`，也不要 DROP 表。\n对应讲义例 49。课程随后可以用 ROLLBACK 撤回；本题只要求删除副本中的行。",
        "DELETE FROM emps",
        extra="CREATE TABLE emps AS SELECT * FROM employees;",
        mode="state",
        source="例49",
        hints=["DELETE FROM emps。", "没有 WHERE 会清空整张表，结构还在。", "DROP TABLE 会连结构一起删掉，本题不要用。"],
    )
    bank.add(
        "delete", 2, "删除副本里的高薪员工",
        "`emps` 是员工副本。删除其中薪金大于或等于 15000 的行。`employees` 不要动。",
        "DELETE FROM emps WHERE salary >= 15000",
        extra="CREATE TABLE emps AS SELECT * FROM employees;",
        mode="state",
    )
    bank.add(
        "delete", 2, "同时符合两个条件才删除",
        "`emps` 是员工副本。删除上司编号是 100 且部门是 90 的行。对应讲义例 48 的 AND 写法。",
        "DELETE FROM emps WHERE manager_id = 100 AND department_id = 90",
        extra="CREATE TABLE emps AS SELECT * FROM employees;",
        mode="state",
        source="例48",
    )
    bank.add(
        "delete", 1, "删除旅行团 TI001",
        "删除 `tour_id` 为 TI001 的旅行团。",
        "DELETE FROM tour WHERE tour_id = 'TI001'",
        setup="tour",
        mode="state",
        source="IA Revision",
    )
    bank.add(
        "delete", 2, "删除附加费为 Y 的短团",
        "删除日数小于 8 且 `extra_fee` 为 Y 的旅行团。",
        "DELETE FROM tour WHERE no_of_days < 8 AND extra_fee = 'Y'",
        setup="tour",
        mode="state",
    )
    bank.add(
        "delete", 2, "删除没有明细的订单",
        "删除没有任何明细的订单。订单 8 目前没有明细。\n不要删除仍有明细的订单。",
        """DELETE FROM orders
WHERE order_id NOT IN (SELECT order_id FROM order_items)""",
        setup="shop",
        mode="state",
    )
    bank.add(
        "delete", 3, "删除已取消的订单",
        "先删除已取消订单的明细，再删除状态为 CANCELLED 的订单。\n顺序不能反，否则外键会报错。",
        """DELETE FROM order_items
WHERE order_id IN (SELECT order_id FROM orders WHERE status = 'CANCELLED');
DELETE FROM orders WHERE status = 'CANCELLED'""",
        setup="shop",
        mode="state",
        hints=["先删 order_items，再删 orders。", "子查询可以找出取消的订单编号。", "如果先删订单，明细仍引用它，语句会失败。"],
    )
    bank.add(
        "delete", 2, "删除客户 Henry",
        "删除电话为 `55510008` 的客户。\n他有一张已取消、仍有明细的订单，所以要先删除明细和订单，再删除客户。",
        """DELETE FROM order_items WHERE order_id IN (SELECT order_id FROM orders WHERE customer_id = 8);
DELETE FROM orders WHERE customer_id = 8;
DELETE FROM customers WHERE customer_id = 8""",
        setup="shop",
        mode="state",
        hints=["客户 8 是 Henry Ma。", "先删明细，再删订单，最后删客户。", "三条 DELETE 用分号分开。"],
    )
    bank.add(
        "delete", 1, "删除已归还且日期早于 2 月的借阅",
        "删除 `return_date` 早于 2024-02-01 的借阅。未归还的不要删。",
        "DELETE FROM loans WHERE return_date < '2024-02-01'",
        setup="library",
        mode="state",
        hints=["NULL 和任何比较都不会成立，所以未归还的记录会留下来。", "WHERE return_date < '2024-02-01'。", "日期格式 YYYY-MM-DD。"],
    )
    bank.add(
        "delete", 1, "退学学生 S005",
        "删除学生 S005。",
        "DELETE FROM student WHERE student_id = 'S005'",
        setup="school",
        mode="state",
    )
    bank.add(
        "delete", 2, "删除请假记录",
        "删除 `emps` 中状态为 LEAVE 的行。",
        "DELETE FROM emps WHERE status = 'LEAVE'",
        setup="staff",
        mode="state",
    )
    bank.add(
        "delete", 3, "DROP、DELETE、清空的差别",
        "资料表 `emps` 是副本。请删除这张表的结构。\n讲义区分：DELETE 删除行，TRUNCATE 清空但留结构，DROP 连结构一起删除。本题使用 DROP TABLE emps。不要动 `employees`。",
        "DROP TABLE emps",
        extra="CREATE TABLE emps AS SELECT * FROM employees WHERE department_id = 60;",
        mode="state",
        source="2.1 DROP / DELETE / TRUNCATE",
        hints=["DROP TABLE emps。", "DELETE FROM emps 只会清空，表还在。", "课程的 TRUNCATE TABLE 在本环境会按清空资料处理，但本题要求把表删掉。"],
    )

    bank.add(
        "ddl", 1, "建立学生资料表",
        "建立资料表 `student`。字段顺序、名称和约束如下：\n"
        "1. `student_id` TEXT，主键\n"
        "2. `student_name` TEXT\n"
        "3. `course_code` TEXT\n"
        "4. `gender` TEXT\n"
        "5. `join_date` TEXT\n"
        "6. `telephone` TEXT\n"
        "7. `education` TEXT\n"
        "8. `resume` TEXT\n"
        "本题先不要加外键。整数和文本请写 INTEGER / TEXT。课程里的 VARCHAR2 会自动转换成 TEXT。对应工作纸 9。",
        """CREATE TABLE student (
  student_id TEXT PRIMARY KEY,
  student_name TEXT,
  course_code TEXT,
  gender TEXT,
  join_date TEXT,
  telephone TEXT,
  education TEXT,
  resume TEXT
)""",
        setup="empty",
        mode="state",
        source="工作纸 9",
        hints=[
            "CREATE TABLE student ( 字段 类型, ... )。",
            "主键写在 student_id 后面：TEXT PRIMARY KEY。",
            "课程的 VARCHAR2(25) 在本环境写 TEXT 即可。",
        ],
    )
    bank.add(
        "ddl", 1, "建立课程资料表",
        "建立资料表 `course`：\n"
        "1. `course_code` TEXT，主键\n"
        "2. `course_name` TEXT，不可为空\n"
        "3. `qf_level` INTEGER\n"
        "4. `credit_pt` INTEGER\n"
        "5. `duration` INTEGER，默认 26\n"
        "对应工作纸 9 的 course。",
        """CREATE TABLE course (
  course_code TEXT PRIMARY KEY,
  course_name TEXT NOT NULL,
  qf_level INTEGER,
  credit_pt INTEGER,
  duration INTEGER DEFAULT 26
)""",
        setup="empty",
        mode="state",
        source="工作纸 9",
    )
    bank.add(
        "ddl", 2, "建立旅行团资料表",
        "按复习资料建立 `tour`：\n"
        "1. `tour_id` TEXT，主键\n"
        "2. `tour_name` TEXT，不可为空，并且不能重复\n"
        "3. `start_date` TEXT，不可为空\n"
        "4. `no_of_days` INTEGER\n"
        "5. `destination` TEXT，默认 Hong Kong\n"
        "6. `extra_fee` TEXT，只能是 Y 或 N\n"
        "7. `tour_fee` INTEGER",
        """CREATE TABLE tour (
  tour_id TEXT PRIMARY KEY,
  tour_name TEXT NOT NULL UNIQUE,
  start_date TEXT NOT NULL,
  no_of_days INTEGER,
  destination TEXT DEFAULT 'Hong Kong',
  extra_fee TEXT CHECK (extra_fee IN ('Y', 'N')),
  tour_fee INTEGER
)""",
        setup="empty",
        mode="state",
        source="IA Revision",
        probes=[
            {
                "sql": "INSERT INTO tour (tour_id, tour_name, start_date, extra_fee) VALUES ('TI100', 'Test', '2024-01-01', 'X')",
                "ok": False,
                "message": "extra_fee 只能是 Y 或 N，写入 X 应该失败。",
            },
            {
                "sql": "INSERT INTO tour (tour_id, tour_name, extra_fee) VALUES ('TI101', 'No Date', 'N')",
                "ok": False,
                "message": "start_date 不可为空。",
            },
            {
                "sql": "INSERT INTO tour (tour_id, tour_name, start_date, extra_fee, tour_fee) VALUES ('TI102', 'OK Tour', '2024-01-01', 'Y', 1000)",
                "ok": True,
                "message": "合法的旅行团应该可以写入。",
            },
        ],
    )
    bank.add(
        "ddl", 2, "建立通知表并自动编号",
        "建立 `notices`。\n"
        "`notice_id` 是 INTEGER 主键并自动递增。\n"
        "`title` 是 TEXT，不可为空。\n"
        "然后插入两行，不要自己写 notice_id：Welcome，以及 Lab closed。\n"
        "课程在 Oracle 里使用 SEQUENCE 和 NEXTVAL；本环境用 AUTOINCREMENT 达到同样效果。",
        """CREATE TABLE notices (
  notice_id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL
);
INSERT INTO notices (title) VALUES ('Welcome');
INSERT INTO notices (title) VALUES ('Lab closed')""",
        setup="empty",
        mode="state",
        source="4.4.2 序列",
        hints=[
            "INTEGER PRIMARY KEY AUTOINCREMENT 会从 1 开始自动编号。",
            "Oracle 写法是 CREATE SEQUENCE，再在 INSERT 里使用 序列名.NEXTVAL。",
            "INSERT 只写 title。",
        ],
    )
    bank.add(
        "constraint", 3, "订单表的检查约束",
        "建立 `orders`：\n"
        "1. `order_id` INTEGER，主键\n"
        "2. `order_date` TEXT，默认 date('now')。课程写 SYSDATE，写 SYSDATE 也可以\n"
        "3. `cust_id` INTEGER，不可为空\n"
        "4. `item_no` INTEGER，不可为空\n"
        "5. `qty` INTEGER，必须介于 100 和 200，包含两端\n"
        "6. `expire_date` TEXT，默认 2028-09-01\n"
        "对应工作纸 5。不要插入资料，只要表结构。",
        """CREATE TABLE orders (
  order_id INTEGER PRIMARY KEY,
  order_date TEXT DEFAULT (date('now')),
  cust_id INTEGER NOT NULL,
  item_no INTEGER NOT NULL,
  qty INTEGER CHECK (qty BETWEEN 100 AND 200),
  expire_date TEXT DEFAULT '2028-09-01'
)""",
        setup="empty",
        mode="state",
        source="工作纸 5",
        probes=[
            {
                "sql": "INSERT INTO orders (order_id, cust_id, item_no, qty) VALUES (1, 10, 1, 50)",
                "ok": False,
                "message": "数量 50 不在 100 到 200 之间，应该被 CHECK 拒绝。",
            },
            {
                "sql": "INSERT INTO orders (order_id, cust_id, item_no, qty) VALUES (2, 10, 1, 150)",
                "ok": True,
                "message": "数量 150 应该可以写入，日期使用默认值。",
            },
            {
                "sql": "INSERT INTO orders (order_id, item_no, qty) VALUES (3, 1, 150)",
                "ok": False,
                "message": "cust_id 不可为空。",
            },
        ],
    )
    bank.add(
        "constraint", 3, "课程与学生的主外键",
        "先建立 `course`，再建立 `student`。\n"
        "course：`course_code` TEXT 主键；`course_name` TEXT 不可为空；`qf_level` INTEGER；`credit_pt` INTEGER；`duration` INTEGER 默认 26。\n"
        "student：`student_id` TEXT 主键；`student_name` TEXT；`course_code` TEXT，外键参照 course(course_code)；`gender` TEXT；`join_date` TEXT；`telephone` TEXT 且唯一；`education` TEXT 不可为空。\n"
        "对应工作纸 13。先建被参照的父表。",
        """CREATE TABLE course (
  course_code TEXT PRIMARY KEY,
  course_name TEXT NOT NULL,
  qf_level INTEGER,
  credit_pt INTEGER,
  duration INTEGER DEFAULT 26
);
CREATE TABLE student (
  student_id TEXT PRIMARY KEY,
  student_name TEXT,
  course_code TEXT,
  gender TEXT,
  join_date TEXT,
  telephone TEXT UNIQUE,
  education TEXT NOT NULL,
  FOREIGN KEY (course_code) REFERENCES course(course_code)
)""",
        setup="empty",
        mode="state",
        source="工作纸 13",
        probes=[
            {
                "sql": """INSERT INTO course (course_code, course_name) VALUES ('IT101', 'Database');
INSERT INTO student (student_id, student_name, course_code, telephone, education)
VALUES ('S001', 'Amy', 'NOPE', '90000001', 'F5')""",
                "ok": False,
                "message": "课程编号不存在时，外键应该拒绝这名学生。",
            },
            {
                "sql": """INSERT INTO course (course_code, course_name) VALUES ('IT101', 'Database');
INSERT INTO student (student_id, student_name, course_code, telephone, education)
VALUES ('S001', 'Amy', 'IT101', '90000001', 'F5')""",
                "ok": True,
                "message": "父表有这门课时，学生应该可以写入。",
            },
            {
                "sql": """INSERT INTO course (course_code, course_name) VALUES ('IT101', 'Database');
INSERT INTO student (student_id, course_code, telephone, education) VALUES ('S001', 'IT101', '90000001', 'F5');
INSERT INTO student (student_id, course_code, telephone, education) VALUES ('S002', 'IT101', '90000001', 'F5')""",
                "ok": False,
                "message": "电话号码唯一，第二位学生不应该使用同一个号码。",
            },
        ],
    )
    bank.add(
        "ddl", 2, "建立图书与会员",
        "建立 `books` 和 `members`。\n"
        "books：`book_id` INTEGER 主键，`title` TEXT 不可为空，`author` TEXT 不可为空，`price` INTEGER。\n"
        "members：`member_id` INTEGER 主键，`member_name` TEXT 不可为空，`city` TEXT。",
        """CREATE TABLE books (
  book_id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  author TEXT NOT NULL,
  price INTEGER
);
CREATE TABLE members (
  member_id INTEGER PRIMARY KEY,
  member_name TEXT NOT NULL,
  city TEXT
)""",
        setup="empty",
        mode="state",
    )
    bank.add(
        "ddl", 2, "建立带外键的借阅表",
        "`books` 和 `members` 已经存在。建立 `loans`：\n"
        "`loan_id` INTEGER 主键，`book_id` INTEGER 不可为空并参照 books，`member_id` INTEGER 不可为空并参照 members，`loan_date` TEXT 不可为空，`return_date` TEXT。",
        """CREATE TABLE loans (
  loan_id INTEGER PRIMARY KEY,
  book_id INTEGER NOT NULL,
  member_id INTEGER NOT NULL,
  loan_date TEXT NOT NULL,
  return_date TEXT,
  FOREIGN KEY (book_id) REFERENCES books(book_id),
  FOREIGN KEY (member_id) REFERENCES members(member_id)
)""",
        setup="library",
        extra="DROP TABLE loans;",
        mode="state",
        hints=["父表 books 和 members 已经在，不要重建它们。", "两个 FOREIGN KEY 都要写。", "如果写错参照表，插入时会失败。"],
    )

    alters = [
        ("增加备注列", "ALTER TABLE emps ADD COLUMN remark TEXT", "为 `emps` 增加文本列 `remark`。", ["ALTER TABLE emps ADD COLUMN remark TEXT。", "课程写 ADD (remark 类型)。本环境要写 ADD COLUMN。", "新列在现有行里是空值。"]),
        ("增加部门编号", "ALTER TABLE emps ADD COLUMN dept_id INTEGER", "为 `emps` 增加整数列 `dept_id`。", None),
        ("增加薪金列", "ALTER TABLE emps ADD COLUMN salary INTEGER", "为 `emps` 增加整数列 `salary`。", None),
        ("增加名字", "ALTER TABLE emps ADD COLUMN first_name TEXT", "为 `emps` 增加文本列 `first_name`。对应工作纸 14。", None),
        ("增加姓氏", "ALTER TABLE emps ADD COLUMN last_name TEXT", "为 `emps` 增加文本列 `last_name`。", None),
        ("删除简历列", "ALTER TABLE emps DROP COLUMN resume", "删除 `emps` 的 `resume` 列。", ["ALTER TABLE emps DROP COLUMN resume。", "课程每次只删除一个字段。", "删除后现有资料里的这一列也会消失。"]),
        ("删除姓名列", "ALTER TABLE emps DROP COLUMN employee_name", "删除 `emps` 的 `employee_name` 列。对应工作纸 14。", None),
        ("状态列改名", "ALTER TABLE emps RENAME COLUMN status TO employment_status", "把 `status` 改名为 `employment_status`。默认值仍然保留。", ["ALTER TABLE emps RENAME COLUMN status TO employment_status。", "课程的 MODIFY 用来改类型或默认值，SQLite 练习这里只改名。", "一次只改一个列名。"]),
        ("报到日改名", "ALTER TABLE emps RENAME COLUMN report_date TO join_date", "把 `report_date` 改名为 `join_date`。", None),
        ("资料表改名", "ALTER TABLE emps RENAME TO empinfo", "把资料表 `emps` 改名为 `empinfo`。", ["ALTER TABLE emps RENAME TO empinfo。", "改名后原来的表名不能再使用。", "资料行会一起带到新表。"]),
    ]
    for title, solution, prompt, hints in alters:
        bank.add("alter", 2, title, prompt, solution, setup="staff", mode="state", source="工作纸 14", hints=hints)
    bank.add(
        "alter", 2, "旅行团增加向导",
        "为 `tour` 增加文本列 `guide_name`，默认值 TBA。",
        "ALTER TABLE tour ADD COLUMN guide_name TEXT DEFAULT 'TBA'",
        setup="tour",
        mode="state",
    )
    bank.add(
        "alter", 2, "目的地列改名",
        "把 `tour.destination` 改名为 `arrival_city`。",
        "ALTER TABLE tour RENAME COLUMN destination TO arrival_city",
        setup="tour",
        mode="state",
        source="IA Revision",
    )
    bank.add(
        "alter", 3, "一次完成工作纸 14 的修改",
        "对 `emps` 依次完成：\n"
        "1. 表名改为 `empinfo`\n"
        "2. 增加 `first_name` TEXT\n"
        "3. 增加 `last_name` TEXT\n"
        "4. 增加 `dept_id` INTEGER\n"
        "5. 增加 `salary` INTEGER\n"
        "6. 删除 `employee_name`\n"
        "7. 把 `status` 改名为 `employment_status`",
        """ALTER TABLE emps RENAME TO empinfo;
ALTER TABLE empinfo ADD COLUMN first_name TEXT;
ALTER TABLE empinfo ADD COLUMN last_name TEXT;
ALTER TABLE empinfo ADD COLUMN dept_id INTEGER;
ALTER TABLE empinfo ADD COLUMN salary INTEGER;
ALTER TABLE empinfo DROP COLUMN employee_name;
ALTER TABLE empinfo RENAME COLUMN status TO employment_status""",
        setup="staff",
        mode="state",
        source="工作纸 14",
    )

    views = [
        ("财务部员工视图", "employee_view_1", "department_id = 100", "工作纸 10"),
        ("行政部员工视图", "employee_view_admin", "department_id = 10", ""),
        ("高薪员工视图", "employee_view_2", "salary >= 10000", "工作纸 10"),
        ("有佣金的员工视图", "employee_view_commission", "commission_pct IS NOT NULL", ""),
    ]
    for title, name, cond, source in views:
        bank.add(
            "view", 2, title,
            f"建立视图 `{name}`。\n包含 `employee_id`, `first_name`, `last_name`, `job_id`, `salary`, `department_id`。\n条件：{cond}。",
            f"""CREATE VIEW {name} AS
SELECT employee_id, first_name, last_name, job_id, salary, department_id
FROM employees
WHERE {cond}""",
            mode="state",
            source=source,
            hints=[
                f"CREATE VIEW {name} AS SELECT ... FROM employees WHERE {cond}。",
                "视图保存的是查询，不复制一份新资料。",
                "字段顺序要和题目一致。若视图已存在，需要先 DROP VIEW。",
            ],
        )
    bank.add(
        "view", 3, "员工部门视图",
        "建立视图 `staff_department`。\n字段：`employee_id`, `last_name`, `department_name`。\n只包含对得上部门的员工。",
        """CREATE VIEW staff_department AS
SELECT e.employee_id, e.last_name, d.department_name
FROM employees e
INNER JOIN departments d ON e.department_id = d.department_id""",
        mode="state",
    )
    bank.add(
        "view", 2, "未归还图书视图",
        "建立视图 `open_loans`。\n字段：`loan_id`, `title`, `member_name`, `loan_date`。\n只要 `return_date` 是空值。",
        """CREATE VIEW open_loans AS
SELECT l.loan_id, b.title, m.member_name, l.loan_date
FROM loans l
INNER JOIN books b ON l.book_id = b.book_id
INNER JOIN members m ON l.member_id = m.member_id
WHERE l.return_date IS NULL""",
        setup="library",
        mode="state",
    )
    bank.add(
        "view", 2, "删除视图后重建",
        "视图 `employee_view_1` 已经存在，条件是部门 100。\n请删除它，再重建为薪金大于或等于 10000 的员工。\n字段仍是 `employee_id`, `first_name`, `last_name`, `salary`。\n工作纸 10 说明视图已存在时不能直接覆盖。",
        """DROP VIEW employee_view_1;
CREATE VIEW employee_view_1 AS
SELECT employee_id, first_name, last_name, salary
FROM employees
WHERE salary >= 10000""",
        extra="""CREATE VIEW employee_view_1 AS
SELECT employee_id, first_name, last_name, salary FROM employees WHERE department_id = 100;""",
        mode="state",
        source="工作纸 10",
    )
    bank.add(
        "view", 3, "各部门人数视图",
        "建立视图 `department_headcount`。\n字段 `department_id`, `department_name`, `cnt`。\n没有员工的部门也要出现，人数为 0。按部门编号排序写入视图即可，查询视图时会按部门编号排序比较。\n提示：用部门左连接员工再分组。",
        """CREATE VIEW department_headcount AS
SELECT d.department_id, d.department_name, COUNT(e.employee_id) AS cnt
FROM departments d
LEFT JOIN employees e ON d.department_id = e.department_id
GROUP BY d.department_id, d.department_name""",
        mode="state",
        hints=[
            "COUNT(e.employee_id) 在没有员工时得到 0；COUNT(*) 会得到 1。",
            "FROM departments LEFT JOIN employees。",
            "GROUP BY 两个部门字段。",
        ],
    )

    bank.add(
        "index", 1, "为电话建立索引",
        "为 `employees.phone_number` 建立索引，名称 `idx_emp_phone`。对应工作纸 11。",
        "CREATE INDEX idx_emp_phone ON employees(phone_number)",
        mode="state",
        source="工作纸 11",
        hints=["CREATE INDEX idx_emp_phone ON employees(phone_number)。", "索引用来加快查找，不改变查询结果。", "名称要和题目一致。"],
    )
    bank.add(
        "index", 2, "姓名复合索引",
        "为 `first_name`, `last_name` 建立复合索引，名称 `idx_emp_name`。列的顺序不要颠倒。",
        "CREATE INDEX idx_emp_name ON employees(first_name, last_name)",
        mode="state",
        source="工作纸 11",
    )
    bank.add(
        "index", 2, "邮箱唯一索引",
        "为 `employees.email` 建立唯一索引，名称 `idx_emp_email`。\n表上已经有唯一约束，本题再按题目要求建立这个名称的唯一索引。",
        "CREATE UNIQUE INDEX idx_emp_email ON employees(email)",
        mode="state",
        hints=["CREATE UNIQUE INDEX，不是普通 INDEX。", "如果邮箱有重复，建立会失败。", "名称是 idx_emp_email。"],
    )
    bank.add(
        "index", 1, "部门编号索引",
        "为 `employees.department_id` 建立索引 `idx_emp_dept`。",
        "CREATE INDEX idx_emp_dept ON employees(department_id)",
        mode="state",
    )
    bank.add(
        "index", 1, "入职日期索引",
        "为 `employees.hire_date` 建立索引 `idx_emp_hire`。",
        "CREATE INDEX idx_emp_hire ON employees(hire_date)",
        mode="state",
    )
    bank.add(
        "index", 2, "商品类别与价格索引",
        "为 `products` 的 `category`, `price` 建立索引 `idx_product_cat_price`。",
        "CREATE INDEX idx_product_cat_price ON products(category, price)",
        setup="shop",
        mode="state",
    )
    bank.add(
        "index", 1, "删除电话索引",
        "索引 `idx_emp_phone` 已经存在。删除它。",
        "DROP INDEX idx_emp_phone",
        extra="CREATE INDEX idx_emp_phone ON employees(phone_number);",
        mode="state",
        hints=["DROP INDEX idx_emp_phone。", "删除索引不会删除资料表里的电话号码。", "课程对应 DROP INDEX。"],
    )
    bank.add(
        "index", 2, "两个索引一起建立",
        "同时建立 `idx_emp_job`（字段 job_id）和 `idx_emp_salary`（字段 salary）。",
        """CREATE INDEX idx_emp_job ON employees(job_id);
CREATE INDEX idx_emp_salary ON employees(salary)""",
        mode="state",
    )

    bank.add(
        "txn", 2, "修改后回滚",
        "用事务把 TI002 的团费改为 3800，然后回滚。\n完成后团费必须仍是原来的 3000。\n需要包含 BEGIN、UPDATE 和 ROLLBACK。",
        """BEGIN;
UPDATE tour SET tour_fee = 3800 WHERE tour_id = 'TI002';
ROLLBACK""",
        setup="tour",
        mode="state",
        expect_same=True,
        must_contain=["begin", "update", "rollback"],
        source="例49 / TCL",
        hints=[
            "BEGIN 开始事务。",
            "更新之后执行 ROLLBACK，修改会被撤销。",
            "课程里的 ROLLBACK 只能撤回到上一次 COMMIT。",
        ],
    )
    bank.add(
        "txn", 2, "修改后提交",
        "用事务把 TI002 的团费改为 3800，然后提交。\n完成后团费必须是 3800。需要包含 BEGIN、UPDATE 和 COMMIT。",
        """BEGIN;
UPDATE tour SET tour_fee = 3800 WHERE tour_id = 'TI002';
COMMIT""",
        setup="tour",
        mode="state",
        must_contain=["begin", "update", "commit"],
        hints=["BEGIN ... UPDATE ... COMMIT。", "COMMIT 之后 ROLLBACK 不能撤掉这次修改。", "WHERE 只限定 TI002。"],
    )
    bank.add(
        "txn", 3, "保存点",
        "开始事务。先把员工 105 的薪金改为 5000。\n建立保存点 `sp1`。再把薪金改为 9000。\n回滚到 `sp1`，然后提交。\n完成后员工 105 的薪金应为 5000。",
        """BEGIN;
UPDATE employees SET salary = 5000 WHERE employee_id = 105;
SAVEPOINT sp1;
UPDATE employees SET salary = 9000 WHERE employee_id = 105;
ROLLBACK TO sp1;
COMMIT""",
        mode="state",
        must_contain=["begin", "savepoint", "rollback", "commit"],
        source="2.1 SAVEPOINT",
        hints=[
            "SAVEPOINT sp1 记下当前状态。",
            "ROLLBACK TO sp1 只撤销保存点之后的修改。",
            "最后要 COMMIT，否则事务没有正常结束。",
        ],
    )
    bank.add(
        "txn", 2, "插入后回滚",
        "用事务向 `departments` 插入部门 999 Public Affairs，经理空，地点 2700，然后回滚。\n完成后不能留下这个部门。",
        """BEGIN;
INSERT INTO departments (department_id, department_name, manager_id, location_id)
VALUES (999, 'Public Affairs', NULL, 2700);
ROLLBACK""",
        mode="state",
        expect_same=True,
        must_contain=["begin", "insert", "rollback"],
    )
    bank.add(
        "txn", 3, "删除后用回滚恢复",
        "用事务删除员工 182，然后回滚。员工 182 必须还在。",
        """BEGIN;
DELETE FROM employees WHERE employee_id = 182;
ROLLBACK""",
        mode="state",
        expect_same=True,
        must_contain=["begin", "delete", "rollback"],
    )
    bank.add(
        "txn", 2, "提交一次库存修改",
        "用事务把 Pen 的库存改为 180，然后提交。",
        """BEGIN;
UPDATE products SET stock = 180 WHERE product_name = 'Pen';
COMMIT""",
        setup="shop",
        mode="state",
        must_contain=["begin", "update", "commit"],
    )

    bank.add(
        "mix", 3, "旅行团复习全流程",
        "从空数据库完成复习资料的主要步骤：\n"
        "1. 按 IA 复习建立 `tour`（字段与「建立旅行团资料表」相同）\n"
        "2. 插入 TI001 Go Japan，2024-03-01，5 天，Japan，附加费 N，团费 5000\n"
        "3. 插入 TI002 Go Taiwan，2024-04-12，10 天，Taiwan，附加费 Y，团费 3000\n"
        "4. 把 TI002 的团费改为 3800\n"
        "5. 删除 TI001",
        """CREATE TABLE tour (
  tour_id TEXT PRIMARY KEY,
  tour_name TEXT NOT NULL UNIQUE,
  start_date TEXT NOT NULL,
  no_of_days INTEGER,
  destination TEXT DEFAULT 'Hong Kong',
  extra_fee TEXT CHECK (extra_fee IN ('Y', 'N')),
  tour_fee INTEGER
);
INSERT INTO tour (tour_id, tour_name, start_date, no_of_days, destination, extra_fee, tour_fee)
VALUES ('TI001', 'Go Japan', '2024-03-01', 5, 'Japan', 'N', 5000);
INSERT INTO tour (tour_id, tour_name, start_date, no_of_days, destination, extra_fee, tour_fee)
VALUES ('TI002', 'Go Taiwan', '2024-04-12', 10, 'Taiwan', 'Y', 3000);
UPDATE tour SET tour_fee = 3800 WHERE tour_id = 'TI002';
DELETE FROM tour WHERE tour_id = 'TI001'""",
        setup="empty",
        mode="state",
        source="IA Revision",
    )
    bank.add(
        "mix", 3, "建表、插入、加薪、删除",
        "建立 `bonus_staff`：`employee_id` INTEGER 主键，`last_name` TEXT 不可为空，`salary` INTEGER。\n"
        "插入 (1, 'King', 24000)、(2, 'Ernst', 6000)、(3, 'Grant', 7000)。\n"
        "把薪金低于 10000 的人加薪 500。\n"
        "删除姓氏为 Grant 的行。",
        """CREATE TABLE bonus_staff (
  employee_id INTEGER PRIMARY KEY,
  last_name TEXT NOT NULL,
  salary INTEGER
);
INSERT INTO bonus_staff (employee_id, last_name, salary) VALUES
(1, 'King', 24000),
(2, 'Ernst', 6000),
(3, 'Grant', 7000);
UPDATE bonus_staff SET salary = salary + 500 WHERE salary < 10000;
DELETE FROM bonus_staff WHERE last_name = 'Grant'""",
        setup="empty",
        mode="state",
    )
    bank.add(
        "mix", 3, "找出部门人数并写入新表",
        "建立 `dept_stats`，放入每个有员工的部门编号和人数。\n字段名必须是 `department_id` 和 `cnt`。",
        """CREATE TABLE dept_stats AS
SELECT department_id, COUNT(*) AS cnt
FROM employees
WHERE department_id IS NOT NULL
GROUP BY department_id""",
        mode="state",
    )
    bank.add(
        "mix", 3, "视图加上索引",
        "建立视图 `it_staff`，包含部门 60 的 `employee_id`, `last_name`, `salary`。\n再为 `employees.email` 建立唯一索引 `idx_mix_email`。",
        """CREATE VIEW it_staff AS
SELECT employee_id, last_name, salary
FROM employees
WHERE department_id = 60;
CREATE UNIQUE INDEX idx_mix_email ON employees(email)""",
        mode="state",
    )
    bank.add(
        "mix", 2, "标记全部未还书为今天之后的日期",
        "把尚未归还的借阅 `return_date` 一律改为 2024-06-01。已有归还日期的不要改。",
        "UPDATE loans SET return_date = '2024-06-01' WHERE return_date IS NULL",
        setup="library",
        mode="state",
    )
    bank.add(
        "mix", 3, "课程人数统计视图",
        "建立视图 `course_size`。\n字段 `course_code`, `course_name`, `cnt`。每门课的学生人数，没有学生也要显示 0。",
        """CREATE VIEW course_size AS
SELECT c.course_code, c.course_name, COUNT(s.student_id) AS cnt
FROM course c
LEFT JOIN student s ON c.course_code = s.course_code
GROUP BY c.course_code, c.course_name""",
        setup="school",
        mode="state",
    )
    bank.add(
        "mix", 3, "复制高薪员工再删除佣金为空的人",
        "建立 `high_pay`，放入薪金大于或等于 12000 的员工的全部字段。\n再从 `high_pay` 删除佣金为空的行。",
        """CREATE TABLE high_pay AS
SELECT * FROM employees WHERE salary >= 12000;
DELETE FROM high_pay WHERE commission_pct IS NULL""",
        mode="state",
    )
    bank.add(
        "mix", 2, "商品涨价并记录",
        "把 Electronics 的价格提高 10，四舍五入到整数。\nSQLite 的 ROUND 可用。价格列本来就是数值。\n只改 `products`。",
        "UPDATE products SET price = ROUND(price + 10, 0) WHERE category = 'Electronics'",
        setup="shop",
        mode="state",
    )


def check_seed():
    ids = {row[0] for row in EMPLOYEES}
    emails = [row[3] for row in EMPLOYEES]
    if len(emails) != len(set(emails)):
        raise SystemExit("duplicate emails")
    for row in EMPLOYEES:
        manager = row[9]
        dept = row[10]
        job = row[6]
        if manager is not None and manager not in ids:
            raise SystemExit(f"missing manager {manager} for {row[0]}")
        if dept is not None and dept not in {d[0] for d in DEPARTMENTS}:
            raise SystemExit(f"missing dept {dept}")
        if job not in {j[0] for j in JOBS}:
            raise SystemExit(f"missing job {job}")
    for dep in DEPARTMENTS:
        if dep[2] is not None and dep[2] not in ids:
            raise SystemExit(f"department manager missing {dep}")


def main():
    global SETUPS
    check_seed()
    SETUPS = build_setups()
    for name in ("hr", "shop", "library", "tour", "staff", "school", "empty"):
        connect(name).close()
    bank = Bank()
    add_hr_questions(bank)
    add_dml_and_ddl(bank)
    errors = validate(bank)
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} errors / {len(bank.questions)} questions")
        sys.exit(1)
    if len(bank.questions) < 300:
        print(f"only {len(bank.questions)} questions")
        sys.exit(1)
    payload = {
        "title": "VIT2605 SQL 练习",
        "course": "Database Concepts",
        "engine": "SQLite，兼容讲义中的常见 Oracle 写法",
        "setups": SETUPS,
        "questions": bank.questions,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {len(bank.questions)} questions to {OUT}")
    for key in LABEL:
        print(f"  {LABEL[key]}: {bank.counts.get(key, 0)}")


if __name__ == "__main__":
    main()
