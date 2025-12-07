from flask import Flask, request, jsonify, send_from_directory
import pandas as pd
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.neighbors import NearestNeighbors
import requests
import os

# ------------------------------
# FLASK APP
# ------------------------------
app = Flask(__name__, static_folder="static")

BOOKS_CSV = "Books.csv"
RATINGS_CSV = "Ratings.csv"


# ------------------------------
# LOAD & PROCESS DATA (SAFE)
# ------------------------------
print("\nLoading dataset...")

books_df = pd.read_csv(BOOKS_CSV, encoding="latin-1", low_memory=False)
books_df = books_df.rename(columns={"Book-Title": "book"})
ratings_df = pd.read_csv(RATINGS_CSV, encoding="latin-1", low_memory=False)
ratings_df = ratings_df.rename(columns={"User-ID": "user_id", "ISBN": "isbn", "Book-Rating": "rating"})

print("Books loaded:", len(books_df))
print("Ratings loaded:", len(ratings_df))

# 1️⃣ FILTER ACTIVE USERS
user_counts = ratings_df["user_id"].value_counts()
active_users = user_counts[user_counts >= 50].index
ratings_df = ratings_df[ratings_df["user_id"].isin(active_users)]

print("Active users (>=50 ratings):", len(active_users))

# 2️⃣ MERGE
merged = ratings_df.merge(
    books_df[["ISBN", "book"]],
    left_on="isbn",
    right_on="ISBN",
    how="inner"
)
merged = merged.dropna(subset=["book"])

print("Merged rows:", len(merged))

# 3️⃣ FILTER POPULAR BOOKS
book_counts = merged["book"].value_counts()
popular_books = book_counts[book_counts >= 30].index
merged = merged[merged["book"].isin(popular_books)]

print("Popular books (>=30 ratings):", len(popular_books))

# 4️⃣ OPTIONAL LIMITS (ENSURE SAFE MEMORY)
MAX_USERS = 3000
MAX_BOOKS = 5000

final_users = merged["user_id"].unique()
final_books = merged["book"].unique()

if len(final_users) > MAX_USERS:
    final_users = np.random.choice(final_users, MAX_USERS, replace=False)
merged = merged[merged["user_id"].isin(final_users)]

if len(final_books) > MAX_BOOKS:
    final_books = np.random.choice(final_books, MAX_BOOKS, replace=False)
merged = merged[merged["book"].isin(final_books)]

print("Final users:", len(merged["user_id"].unique()))
print("Final books:", len(merged["book"].unique()))

# 5️⃣ SAFE PIVOT TABLE
print("Creating pivot table...")
book_pivot = merged.pivot_table(
    index="book",
    columns="user_id",
    values="rating",
    fill_value=0
)

print("Pivot table shape:", book_pivot.shape)

# 6️⃣ TRAIN MODEL
print("Training recommender model...")
book_sparse = csr_matrix(book_pivot.values)
model = NearestNeighbors(metric="cosine", algorithm="brute")
model.fit(book_sparse)

print("Model ready!\n")


# ------------------------------
# RECOMMENDER FUNCTION
# ------------------------------
def recommend(book_name, k=6):
    if book_name not in book_pivot.index:
        return []

    idx = np.where(book_pivot.index == book_name)[0][0]

    distances, indices = model.kneighbors(
        book_pivot.iloc[idx, :].values.reshape(1, -1),
        n_neighbors=k
    )

    recs = [
        book_pivot.index[i]
        for i in indices[0]
        if book_pivot.index[i] != book_name
    ]

    return recs


# ------------------------------
# ROUTES
# ------------------------------
@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/books")
def all_books():
    return jsonify(list(book_pivot.index))


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    data = request.get_json(force=True)
    book = data.get("book", "")
    recs = recommend(book)
    
    if not recs:
        return jsonify({"error": "Book not found or no recommendations available"}), 404
    
    return jsonify({"base": book, "recommendations": recs})


@app.route("/api/google")
def google_books():
    q = request.args.get("q", "")
    if not q:
        return jsonify({"items": []})

    url = f"https://www.googleapis.com/books/v1/volumes?q={requests.utils.quote(q)}"
    
    try:
        r = requests.get(url, timeout=5)
        return jsonify(r.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)


# ------------------------------
# RUN SERVER
# ------------------------------
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
