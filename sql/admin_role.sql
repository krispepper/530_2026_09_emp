-- Purpose: Adds the Admin role and makes Cynthia Luizia (10001) an Admin, so only
-- Admins can open the Integrity page (story: Admin Access to the Integrity Page).
-- Author: Cynthia Luizia. Run once in dev, then in UAT.
ALTER TABLE Employees
  MODIFY role ENUM('Auditor','Manager','Employee','Admin') NOT NULL;

-- Admin user for testing (log in as Admin / Cynthia Luizia)
UPDATE Employees SET role = 'Admin' WHERE employeeID = 10001;
