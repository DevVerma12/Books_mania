import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import MinMaxScaler

GENRES = ["Self-Help", "Romance", "Fantasy", "Science Fiction",
          "Thriller", "Mystery", "Historical Fiction", "Memoir/Biography"]

class BookRecommender:
    def __init__(self, books):
        self.books = books
        self.scaler = MinMaxScaler()
        self.model = LinearRegression()
        self._train()

    def _book_features(self, book, target_genre, target_rating):
        """Extract feature vector for a candidate book given a target search context."""
        genre_match = 1.0 if book["genre"] == target_genre else 0.0
        rating_norm = book["rating"] / 5.0
        year_norm = (book["year"] - 1800) / (2025 - 1800)
        is_classic = 1.0 if book["year"] < 1980 else 0.0
        rating_diff = 1.0 - abs(book["rating"] - target_rating) / 5.0
        # Popularity proxy: higher-rated books have more "weight"
        popularity = book["rating"] / 5.0
        return [genre_match, rating_norm, year_norm, is_classic, rating_diff, popularity]

    def _train(self):
        """Train LinearRegression on synthetic scoring data."""
        X, y = [], []
        for book in self.books:
            for target_book in self.books:
                if book["id"] == target_book["id"]:
                    continue
                features = self._book_features(book, target_book["genre"], target_book["rating"])
                # Synthetic score: high if same genre + high rating + similar rating
                score = (
                    2.5 * (1 if book["genre"] == target_book["genre"] else 0)
                    + 1.5 * (book["rating"] / 5.0)
                    + 1.0 * (1.0 - abs(book["rating"] - target_book["rating"]) / 5.0)
                    + 0.5 * np.random.normal(0, 0.1)  # small noise
                )
                X.append(features)
                y.append(min(max(score, 0), 5))

        X_arr = np.array(X)
        y_arr = np.array(y)
        self.scaler.fit(X_arr)
        X_scaled = self.scaler.transform(X_arr)
        self.model.fit(X_scaled, y_arr)

    def get_recommendations(self, book_id, n=8):
        """Return top N recommended books for a given book_id."""
        source = next((b for b in self.books if b["id"] == book_id), None)
        if not source:
            return []

        candidates = []
        for book in self.books:
            if book["id"] == book_id:
                continue
            features = self._book_features(book, source["genre"], source["rating"])
            features_arr = np.array([features])
            features_scaled = self.scaler.transform(features_arr)
            score = self.model.predict(features_scaled)[0]
            candidates.append((score, book))

        candidates.sort(key=lambda x: x[0], reverse=True)
        return [book for _, book in candidates[:n]]

    def get_personalized(self, rated_books, n=10):
        """
        Get personalized recommendations based on a user's review history.
        rated_books: list of (book_id, user_rating) tuples
        """
        if not rated_books:
            # Return highest rated books overall
            sorted_books = sorted(self.books, key=lambda b: b["rating"], reverse=True)
            return sorted_books[:n]

        # Weight genres by user's average rating in each genre
        genre_scores = {}
        avg_rating_in_genre = {}
        for book_id, user_rating in rated_books:
            book = next((b for b in self.books if b["id"] == book_id), None)
            if not book:
                continue
            g = book["genre"]
            genre_scores.setdefault(g, []).append(user_rating)

        for g, ratings in genre_scores.items():
            avg_rating_in_genre[g] = sum(ratings) / len(ratings)

        # Build a pseudo-target: genre = most enjoyed genre, rating = avg
        if avg_rating_in_genre:
            fav_genre = max(avg_rating_in_genre, key=avg_rating_in_genre.get)
            avg_rating = sum(avg_rating_in_genre.values()) / len(avg_rating_in_genre)
        else:
            fav_genre = "Self-Help"
            avg_rating = 4.0

        rated_ids = {bid for bid, _ in rated_books}
        candidates = []
        for book in self.books:
            if book["id"] in rated_ids:
                continue
            features = self._book_features(book, fav_genre, avg_rating)
            features_arr = np.array([features])
            features_scaled = self.scaler.transform(features_arr)
            score = self.model.predict(features_scaled)[0]
            candidates.append((score, book))

        candidates.sort(key=lambda x: x[0], reverse=True)
        return [book for _, book in candidates[:n]]
