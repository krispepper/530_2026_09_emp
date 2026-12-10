/* Purpose: This JavaScript file handles the submission of performance reviews on the dashboard page. 
          It manages form submission, user feedback and validation.
   Author: Cynthia Luizia
*/  
const reviewForm = document.getElementById("reviewForm");
const reviewType = document.getElementById("reviewType");
const periodSelect = document.getElementById("periodID");
const privacyNote = document.getElementById("privacyNote");
const notice = document.getElementById("notice");
const statusInput = document.getElementById("status");
const submitButton = document.getElementById("submitButton");
const deleteButton = document.getElementById("deleteButton");
const draftButton = document.getElementById("draftButton");
const reviewInput = document.getElementById("reviewID");
const draftNote = document.getElementById("draftNote");

//Display a notice message to the user
function showNotice(message, type = "success") {
    notice.textContent = message;
    notice.className = `notice ${type === "success" ? "" : type}`;
    notice.hidden = false;
}

// Update the review type and privacy message 
function updateReviewType() {
    const selectedPeriod = periodSelect.options[periodSelect.selectedIndex];

    if (selectedPeriod && selectedPeriod.dataset.confidential === "true") {
        reviewType.value = "confidential";
    }

    const isConfidential = reviewType.value === "confidential";

    privacyNote.textContent = isConfidential
        ? "This is a confidential review. Your name will be hidden from the employee receiving the feedback."
        : "This is an open review and your name will be shown with this review.";

    submitButton.textContent = isConfidential
        ? "Submit confidential review"
        : "Submit open review";
}

//Listen for dropdown changes 
reviewType.addEventListener("change", updateReviewType);
periodSelect.addEventListener("change", updateReviewType);

//Handle the form submission
reviewForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    if (!reviewForm.reportValidity()) {
        return;
    }

    const isConfidential = reviewType.value === "confidential";

    const previousStatus = statusInput.value;

    statusInput.value = "Submitted";
    submitButton.disabled = true;
    submitButton.textContent = "Submitting...";

    try {
        const submitURL = reviewInput.value ? "/edit-draft" : reviewForm.action;

        const response = await fetch(submitURL, {
            method: "POST",
            body: new FormData(reviewForm)
        });

        // The server answers with plain text, e.g. "Submitted" or "Review was submitted"
        const message = await response.text();

        if (!response.ok) {
            throw new Error(message || "The review could not be submitted.");
        }

        const successMessage = message === "Submitted"
            ? (isConfidential
                ? "Confidential review submitted successfully."
                : "Open review submitted successfully.")
            : message;

        showNotice(successMessage);

        statusInput.value = "Submitted";

        reviewForm.reset();
        // The submitted draft is finished, so the next review starts as a new one
        reviewInput.value = "";
        if (draftNote) draftNote.hidden = true;
        updateReviewType();

    } catch (error) {
        statusInput.value = previousStatus;

        showNotice(
            error.message || "Unable to submit the review. Please try again.",
            "error"
        );
    } finally {
        submitButton.disabled = false;
        updateReviewType();
    }
});

// Save review as a draft
draftButton.addEventListener("click", async function () {

    if (!reviewForm.reportValidity()) {
        return;
    }

    statusInput.value = "Draft";
    draftButton.disabled = true;
    draftButton.textContent = "Saving...";

    try {
        const response = await fetch("/save-draft", {
            method: "POST",
            body: new FormData(reviewForm)
        });

        // The server answers with JSON: { message, reviewID }
        const result = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(result.message || "Unable to save draft.");
        }

        // Keep the draft's ID so the next Save updates the same draft and Submit submits it
        reviewInput.value = result.reviewID;

        showNotice(result.message || "Draft saved.");

    } catch (error) {
        showNotice(
            error.message || "Unable to save draft. Please try again.",
            "error"
        );
    } finally {
        draftButton.disabled = false;
        draftButton.textContent = "Save Draft";
    }
});

//Handle the clear form button click
deleteButton.addEventListener("click", function () {
    const confirmed = window.confirm("Clear the information entered in this form?");
    if (!confirmed) return;

    reviewForm.reset();
    statusInput.value = "In Progress";
    showNotice("Form cleared.");
    updateReviewType();
});

updateReviewType();

/* AI-assisted: Used ChatGPT for help creating the Save Draft feature, including saving the review information and 
keeping track of the draft ID. Reviewed and added to the application */