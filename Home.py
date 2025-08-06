
import streamlit as st
from datetime import datetime, timedelta
from db import init_db, get_connection

init_db()
st.title("📚 Department Library Management (Single Page)")

# Section: Add Book
st.header("Add a Book")
with st.form("add_book"):
    title = st.text_input("Title")
    author = st.text_input("Author")
    copies = st.number_input("Total Copies", 1, 100, 1)
    add_submitted = st.form_submit_button("Add Book")
    if add_submitted and title.strip():
        conn = get_connection()
        conn.execute("INSERT INTO books (title, author, total_copies, available_copies) VALUES (?, ?, ?, ?)", (title, author, copies, copies))
        conn.commit()
        conn.close()
        st.success(f"Book '{title}' added successfully!")

# Section: Remove Book
st.header("Remove a Book")
conn = get_connection()
books = conn.execute("SELECT id, title FROM books").fetchall()
conn.close()
book_to_remove = st.selectbox("Select Book to Remove", books, format_func=lambda x: x[1]) if books else None
if st.button("Remove Book"):
    if book_to_remove:
        conn = get_connection()
        conn.execute("DELETE FROM books WHERE id=?", (book_to_remove[0],))
        conn.commit()
        conn.close()
        st.success(f"Book '{book_to_remove[1]}' removed.")

# Section: Issue Book
st.header("Issue a Book")
conn = get_connection()
students = conn.execute("SELECT id, name FROM students").fetchall()
available_books = conn.execute("SELECT id, title FROM books WHERE available_copies > 0").fetchall()
conn.close()
issue_book = st.selectbox("Select Book to Issue", available_books, format_func=lambda x: x[1]) if available_books else None
issue_student = st.selectbox("Select Student", students, format_func=lambda x: x[1]) if students else None
if st.button("Lend Book"):
    if issue_book and issue_student:
        borrow_date = datetime.now()
        due_date = borrow_date + timedelta(days=14)
        conn = get_connection()
        conn.execute("INSERT INTO transactions (student_id, book_id, borrow_date, due_date) VALUES (?, ?, ?, ?)",
                     (issue_student[0], issue_book[0], borrow_date.strftime("%Y-%m-%d"), due_date.strftime("%Y-%m-%d")))
        conn.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id=?", (issue_book[0],))
        conn.commit()
        conn.close()
        st.success(f"Lent '{issue_book[1]}' to {issue_student[1]} until {due_date.strftime('%Y-%m-%d')}")

# Section: Transaction Log
st.header("Transaction Log")
conn = get_connection()
transactions = conn.execute(
    """SELECT t.id, s.name, b.title, t.borrow_date, t.due_date, t.return_date
           FROM transactions t
           JOIN students s ON t.student_id = s.id
           JOIN books b ON t.book_id = b.id
           ORDER BY t.id DESC""").fetchall()
conn.close()
for tx in transactions:
    tx_id, student_name, book_title, borrow_date, due_date, return_date = tx
    st.write(f"**{book_title}** - {student_name} | Borrowed: {borrow_date} | Due: {due_date} | Returned: {return_date if return_date else 'Not yet'}")
    if not return_date:
        if st.button(f"Return #{tx_id}", key=f"return_{tx_id}"):
            return_date_val = datetime.now().strftime("%Y-%m-%d")
            conn = get_connection()
            conn.execute("UPDATE transactions SET return_date=? WHERE id=?", (return_date_val, tx_id))
            conn.execute("UPDATE books SET available_copies = available_copies + 1 WHERE id=(SELECT book_id FROM transactions WHERE id=?)", (tx_id,))
            conn.commit()
            conn.close()
            st.success("Book returned successfully!")
