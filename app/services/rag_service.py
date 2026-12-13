"""Local TF-IDF retrieval over the admissions documents."""
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA = Path(__file__).resolve().parents[2] / "data" / "admission_docs"
class AdmissionIndex:
    DATA = DATA
    def __init__(self):
        self.chunks: list[tuple[str, str]] = []
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = None
        self.rebuild()
    def rebuild(self):
        DATA.mkdir(parents=True, exist_ok=True)
        self.chunks = []
        for path in DATA.glob("*.txt"):
            content = path.read_text(encoding="utf-8")
            for i in range(0, len(content), 850):
                chunk = content[i:i+1000].strip()
                if chunk:
                    self.chunks.append((path.name, chunk))
        if self.chunks:
            self.matrix = self.vectorizer.fit_transform([c for _, c in self.chunks])
    def query(self, text: str, k: int = 3):
        if self.matrix is None:
            return []
        vec = self.vectorizer.transform([text])
        scores = cosine_similarity(vec, self.matrix).ravel()
        order = scores.argsort()[::-1][:k]
        return [(self.chunks[i][0], self.chunks[i][1]) for i in order if scores[i] > 0.02]

index = AdmissionIndex()
