-- Purpose: Lets confidential reviews be filtered by review period, like open reviews
-- (story: Review visibility). Run once in dev, then in UAT.
-- Author: Maaz Majeed
ALTER TABLE SubmitConfidentialReview
  ADD COLUMN periodID INT NULL AFTER employeeID;
