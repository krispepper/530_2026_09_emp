-- Author: Branson Jamanram
-- Description: Creates a SubmitReview table that allows users to input their review
-- Based on their employee information or information entered

CREATE TABLE SubmitReview(
	`reviewID` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    `reviewerID` INT NOT NULL,
    `employeeID` INT NOT NULL,
    `periodID` INT NOT NULL,
    `reviewType` VARCHAR(20) NOT NULL,
    `feedback` VARCHAR(1000) NOT NULL,
    `submissionDate` DATE NOT NULL,
    `status` VARCHAR (20) NOT NULL,
    FOREIGN KEY (`employeeID`)
    REFERENCES Employees(employeeID),
    FOREIGN KEY (`reviewerID`)
    REFERENCES Employees(employeeID),
	FOREIGN KEY (`periodID`)
    REFERENCES ReviewPeriods(periodID)
    );