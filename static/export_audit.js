// Purpose: Sends the export form in the background, downloads the JSON file and shows the
// "Export complete: ..." or error message without reloading the page, so ticked boxes stay ticked.
// Author: Maaz Majeed

const exportForm = document.getElementById("exportForm");
const exportMessage = document.getElementById("exportMessage");

// Show a success or error message above the form
function showExportMessage(text, isError) {
    exportMessage.textContent = text;
    exportMessage.className = isError ? "export-error" : "export-success";
    exportMessage.hidden = false;
}

// Save the downloaded file using the name the server gave it
function saveFile(blob, disposition) {
    const match = (disposition || "").match(/filename=([^;]+)/);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = match ? match[1] : "review-audit.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(link.href);
}

exportForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(exportForm);
    // The clicked button says whether to export the ticked employees or everyone
    data.set("scope", event.submitter ? event.submitter.value : "selected");

    try {
        const response = await fetch(exportForm.action, {
            method: "POST",
            body: data,
            headers: { "X-Requested-With": "fetch" }
        });
        if (!response.ok) {
            showExportMessage(await response.text(), true);
            return;
        }
        saveFile(await response.blob(), response.headers.get("Content-Disposition"));
        showExportMessage(response.headers.get("X-Export-Message"), false);
    } catch (error) {
        showExportMessage("The export could not be completed. Please try again.", true);
    }
});
