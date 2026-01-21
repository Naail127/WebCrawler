import math
import re
import json
import os


class SearchEngine:
    def __init__(self):
        self.file_path = "search_data.json"
        self.documents = {}  # { url: text }
        self.inverted_index = {}

    def load_data(self):
        if os.path.exists(self.file_path):
            with open(self.file_path, 'r') as f:
                data = json.load(f)
                self.documents = data.get('documents', {})
                self.inverted_index = data.get('index', {})

    def save_data(self):
        with open(self.file_path, 'w') as f:
            json.dump({'documents': self.documents, 'index': self.inverted_index}, f)

    def tokenize(self, text):
        return re.findall(r'\b\w+\b', text.lower())

    # NEW: Merges new crawled data into existing data
    def update_index(self, new_documents):
        # 1. Add new docs to our collection
        self.documents.update(new_documents)
        print(f"Total documents in database: {len(self.documents)}")

        # 2. Re-calculate the Index (TF-IDF)
        print("Re-indexing database...")
        tf = {}
        for url, text in self.documents.items():
            tokens = self.tokenize(text)
            token_counts = {}
            for token in tokens:
                token_counts[token] = token_counts.get(token, 0) + 1
            tf[url] = token_counts

        total_docs = len(self.documents)
        idf = {}
        all_words = set(word for doc in tf.values() for word in doc)

        for word in all_words:
            doc_count = sum(1 for doc in tf.values() if word in doc)
            idf[word] = math.log(total_docs / (1 + doc_count))

        self.inverted_index = {}
        for url, doc_tf in tf.items():
            for word, count in doc_tf.items():
                score = count * idf[word]
                if word not in self.inverted_index:
                    self.inverted_index[word] = {}
                self.inverted_index[word][url] = score

        self.save_data()
        print("Index Updated and Saved!")

    def search(self, query):
        tokens = self.tokenize(query)
        scores = {}
        for token in tokens:
            if token in self.inverted_index:
                for url, score in self.inverted_index[token].items():
                    scores[url] = scores.get(url, 0) + score
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)