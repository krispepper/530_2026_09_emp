# Purpose: Unit tests for detecting changes to submitted reviews.
# Author: Maaz Majeed
from datetime import date

from models.review_integrity import ReviewIntegrity, VERIFIED, TAMPERED, DELETED

OPEN_REVIEW = {'reviewID': 1, 'reviewerID': 10002, 'employeeID': 10003,
               'feedback': 'Great teamwork', 'submissionDate': date(2026, 11, 21),
               'reviewType': 'open'}


class FakeDatabase:
    def __init__(self, reviews=(), fingerprints=None):
        self.reviews = [dict(review) for review in reviews]
        self.fingerprints = dict(fingerprints or {})

    def query(self, sql, params=None):
        if 'FROM ReviewFingerprints' in sql:
            return [{'reviewType': kind, 'reviewID': review_id, 'contentHash': digest}
                    for (kind, review_id), digest in self.fingerprints.items()]
        return [dict(review) for review in self.reviews
                if review.get('status', 'Submitted') == 'Submitted']

    def execute(self, sql, params=None):
        review_type, review_id, content_hash = params
        self.fingerprints[(review_type, review_id)] = content_hash
        return 1


def use_fake(monkeypatch, fake):
    monkeypatch.setattr('models.review_integrity.Database.get_instance', lambda: fake)


def test_same_review_gives_same_hash():
    assert ReviewIntegrity.compute_hash(OPEN_REVIEW) == ReviewIntegrity.compute_hash(dict(OPEN_REVIEW))


def test_changed_feedback_gives_different_hash():
    changed = dict(OPEN_REVIEW, feedback='Poor teamwork')
    assert ReviewIntegrity.compute_hash(changed) != ReviewIntegrity.compute_hash(OPEN_REVIEW)


def test_new_review_is_fingerprinted_and_verified(monkeypatch):
    fake = FakeDatabase(reviews=[OPEN_REVIEW])
    use_fake(monkeypatch, fake)
    results = ReviewIntegrity.check_all()
    assert ('Open', 1) in fake.fingerprints
    assert [result['status'] for result in results] == [VERIFIED]


def test_confidential_review_type_is_normalized_and_edits_are_flagged(monkeypatch):
    original = dict(OPEN_REVIEW, reviewType='confidential')
    original_hash = ReviewIntegrity.compute_hash(dict(original, reviewType='Confidential'))
    edited = dict(original, feedback='Poor teamwork')
    use_fake(monkeypatch, FakeDatabase(reviews=[edited],
                                       fingerprints={('Confidential', 1): original_hash}))
    results = ReviewIntegrity.check_all()
    assert results[0]['reviewType'] == 'Confidential'
    assert results[0]['status'] == TAMPERED


def test_deleted_review_is_flagged(monkeypatch):
    digest = ReviewIntegrity.compute_hash(dict(OPEN_REVIEW, reviewType='Open'))
    use_fake(monkeypatch, FakeDatabase(fingerprints={('Open', 1): digest}))
    results = ReviewIntegrity.check_all()
    assert results == [{'reviewType': 'Open', 'reviewID': 1, 'employeeID': None,
                        'submissionDate': None, 'status': DELETED}]
