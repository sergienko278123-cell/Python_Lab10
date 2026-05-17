import psycopg2
from faker import Faker
import random
from tabulate import tabulate
from datetime import timedelta

# Налаштування підключення до БД (дані з docker-compose.yml)
DB_CONFIG = {
    "dbname": "software_company",
    "user": "admin",
    "password": "password123",
    "host": "127.0.0.1",
    "port": "5433"
}

fake = Faker('uk_UA')

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

def setup_database():
    """Створення таблиць та заповнення їх даними"""
    conn = get_connection()
    cur = conn.cursor()

    print("--- Створення таблиць ---")
    # Таблиця: Програмісти
    cur.execute("""
        DROP TABLE IF EXISTS error_fixes;
        DROP TABLE IF EXISTS errors;
        DROP TABLE IF EXISTS programmers;
        
        CREATE TABLE programmers (
            programmer_id SERIAL PRIMARY KEY,
            last_name VARCHAR(50) NOT NULL,
            first_name VARCHAR(50) NOT NULL,
            phone VARCHAR(20) NOT NULL
        );
    """)

    # Таблиця: Помилки
    cur.execute("""
        CREATE TABLE errors (
            error_id SERIAL PRIMARY KEY,
            description TEXT NOT NULL,
            date_received DATE NOT NULL,
            error_level VARCHAR(20) CHECK (error_level IN ('критична', 'важлива', 'незначна')),
            category VARCHAR(50) CHECK (category IN ('інтерфейс', 'дані', 'розрахунковий алгоритм', 'інше', 'невідома категорія')),
            source VARCHAR(20) CHECK (source IN ('користувач', 'тестувальник'))
        );
    """)

    # Таблиця: Виправлення помилок
    cur.execute("""
        CREATE TABLE error_fixes (
            fix_id SERIAL PRIMARY KEY,
            error_id INT REFERENCES errors(error_id) ON DELETE CASCADE,
            start_date DATE NOT NULL,
            fix_term_days INT CHECK (fix_term_days IN (1, 2, 3)),
            programmer_id INT REFERENCES programmers(programmer_id) ON DELETE SET NULL,
            daily_rate DECIMAL(10, 2) NOT NULL
        );
    """)

    print("--- Генерація та заповнення даними ---")
    
    # Генерація 4 програмістів
    for _ in range(4):
        cur.execute("""
            INSERT INTO programmers (last_name, first_name, phone)
            VALUES (%s, %s, %s)
        """, (fake.last_name(), fake.first_name(), fake.phone_number()[:20]))

    # Генерація 20 помилок
    levels = ['критична', 'важлива', 'незначна']
    categories = ['інтерфейс', 'дані', 'розрахунковий алгоритм', 'інше', 'невідома категорія']
    sources = ['користувач', 'тестувальник']
    
    for _ in range(20):
        cur.execute("""
            INSERT INTO errors (description, date_received, error_level, category, source)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            fake.sentence(nb_words=5),
            fake.date_between(start_date='-1y', end_date='today'),
            random.choice(levels),
            random.choice(categories),
            random.choice(sources)
        ))

    # Генерація виправлень помилок (прив'язуємо програмістів до помилок)
    cur.execute("SELECT error_id, date_received FROM errors;")
    errors_data = cur.fetchall()
    
    for err in errors_data:
        error_id, date_received = err
        start_date = date_received + timedelta(days=random.randint(1, 5))
        cur.execute("""
            INSERT INTO error_fixes (error_id, start_date, fix_term_days, programmer_id, daily_rate)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            error_id,
            start_date,
            random.choice([1, 2, 3]),
            random.randint(1, 4), # ID програміста від 1 до 4
            round(random.uniform(1000, 5000), 2) # Оплата за день
        ))

    conn.commit()
    cur.close()
    conn.close()
    print("БД успішно створена та заповнена!\n")

def print_table(query, headers, title):
    """Допоміжна функція для форматованого виводу таблиць"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchall()
    print(f"\n{'-'*10} {title} {'-'*10}")
    print(tabulate(rows, headers=headers, tablefmt="grid"))
    cur.close()
    conn.close()

def display_db_structure():
    """Вивід структури всіх таблиць"""
    tables = ['programmers', 'errors', 'error_fixes']
    for table in tables:
        query = f"""
        SELECT column_name, data_type, character_maximum_length 
        FROM information_schema.columns 
        WHERE table_name = '{table}';
        """
        print_table(query, ['Column Name', 'Data Type', 'Max Length'], f"Структура таблиці: {table}")

def display_all_data():
    """Вивід всіх даних з таблиць"""
    print_table("SELECT * FROM programmers;", ["ID", "Прізвище", "Ім'я", "Телефон"], "Дані: Програмісти")
    print_table("SELECT * FROM errors;", ["ID", "Опис", "Дата", "Рівень", "Категорія", "Джерело"], "Дані: Помилки")
    print_table("SELECT * FROM error_fixes;", ["ID Виправлення", "ID Помилки", "Дата початку", "Термін (дні)", "ID Програміста", "Ставка/день"], "Дані: Виправлення")

def execute_queries():
    """Виконання запитів за варіантом 8"""
    print("\n\n==== ВИКОНАННЯ ЗАПИТІВ (ВАРІАНТ 8) ====\n")

    # 1. Відобразити всі критичні помилки. Відсортувати по коду помилки
    q1 = "SELECT * FROM errors WHERE error_level = 'критична' ORDER BY error_id;"
    print_table(q1, ["ID", "Опис", "Дата", "Рівень", "Категорія", "Джерело"], "1. Всі критичні помилки")

    # 2. Порахувати кількість помилок кожного рівня (підсумковий запит)
    q2 = "SELECT error_level, COUNT(error_id) FROM errors GROUP BY error_level;"
    print_table(q2, ["Рівень помилки", "Кількість"], "2. Кількість помилок кожного рівня")

    # 3. Порахувати вартість роботи програміста при виправленні кожної помилки
    q3 = """
        SELECT f.fix_id, e.description, p.last_name, f.fix_term_days, f.daily_rate, (f.fix_term_days * f.daily_rate) as total_cost
        FROM error_fixes f
        JOIN errors e ON f.error_id = e.error_id
        JOIN programmers p ON f.programmer_id = p.programmer_id;
    """
    print_table(q3, ["ID Виправлення", "Помилка", "Програміст", "Дні", "Ставка/день", "Загальна вартість"], "3. Вартість виправлення кожної помилки")

    # 4. Відобразити всі помилки, які надійшли із заданого джерела (параметр = 'тестувальник')
    source_param = 'тестувальник'
    q4 = f"SELECT * FROM errors WHERE source = '{source_param}';"
    print_table(q4, ["ID", "Опис", "Дата", "Рівень", "Категорія", "Джерело"], f"4. Помилки з джерела: {source_param}")

    # 5. Порахувати кількість помилок, які надійшли від користувачів та тестувальників
    q5 = "SELECT source, COUNT(*) FROM errors GROUP BY source;"
    print_table(q5, ["Джерело", "Кількість помилок"], "5. Підрахунок помилок за джерелом")

    # 6. Порахувати кількість критичних, важливих, незначних помилок, виправлених кожним програмістом (перехресний запит)
    q6 = """
        SELECT p.last_name || ' ' || p.first_name AS programmer_name,
               SUM(CASE WHEN e.error_level = 'критична' THEN 1 ELSE 0 END) AS critical,
               SUM(CASE WHEN e.error_level = 'важлива' THEN 1 ELSE 0 END) AS important,
               SUM(CASE WHEN e.error_level = 'незначна' THEN 1 ELSE 0 END) AS minor
        FROM error_fixes f
        JOIN errors e ON f.error_id = e.error_id
        JOIN programmers p ON f.programmer_id = p.programmer_id
        GROUP BY p.programmer_id, p.last_name, p.first_name;
    """
    print_table(q6, ["Програміст", "Критичні", "Важливі", "Незначні"], "6. Кількість помилок різних рівнів по кожному програмісту")

if __name__ == "__main__":
    try:
        setup_database()
        display_db_structure()
        display_all_data()
        execute_queries()
    except Exception as e:
        print(f"Сталася помилка: {e}")