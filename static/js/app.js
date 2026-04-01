/**
 * Live Spreadsheet Editor JS
 * Handles auto-save, tab switching, and data polling for collaborative editing.
 */

document.addEventListener("DOMContentLoaded", () => {
    // Check if we are on a shared document editor page
    const spreadsheetContainer = document.querySelector(".spreadsheet-container");
    if (!spreadsheetContainer) return;

    const saveStatus = document.getElementById("save-status");
    const addRowBtn = document.getElementById("add-row-btn");
    const tabs = document.querySelectorAll(".sheet-tab");
    const sheets = document.querySelectorAll(".sheet-table-wrap");

    let currentSheetIndex = 0;
    let isSaving = false;

    // --- Tab Switching ---
    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            const index = tab.getAttribute("data-sheet");
            currentSheetIndex = parseInt(index);

            // Update UI
            tabs.forEach(t => t.classList.remove("active"));
            tab.classList.add("active");

            sheets.forEach(s => s.classList.add("hidden"));
            document.getElementById(`sheet-${index}`).classList.remove("hidden");
        });
    });

    // --- Auto-Save on Edit ---
    spreadsheetContainer.addEventListener("input", (e) => {
        if (!e.target.classList.contains("cell-editor")) return;

        const cell = e.target;
        const sheetIdx = cell.getAttribute("data-sheet-idx");
        const rowIdx = cell.getAttribute("data-row-idx");
        const colIdx = cell.getAttribute("data-col-idx");
        const value = cell.innerText.trim();

        updateStatus("Saving...", "saving");

        // Debounce saving
        clearTimeout(cell.saveTimeout);
        cell.saveTimeout = setTimeout(() => {
            saveCell(sheetIdx, rowIdx, colIdx, value);
        }, 800);
    });

    async function saveCell(sheetIndex, rowIndex, colIndex, value) {
        try {
            const response = await fetch(SAVE_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    sheet_index: parseInt(sheetIndex),
                    row_index: parseInt(rowIndex),
                    col_index: parseInt(colIndex),
                    value: value
                })
            });

            const result = await response.json();
            if (result.ok) {
                updateStatus("All changes saved", "saved");
            } else {
                updateStatus("Error saving change", "error");
            }
        } catch (err) {
            console.error("Save error:", err);
            updateStatus("Connection error", "error");
        }
    }

    // --- Add New Row ---
    if (addRowBtn) {
        addRowBtn.addEventListener("click", async () => {
            updateStatus("Adding row...", "saving");
            try {
                const response = await fetch(ADD_ROW_URL, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ sheet_index: currentSheetIndex })
                });
                const result = await response.json();
                if (result.ok) {
                    // Simplest way to show new row is to reload or poll
                    // We'll trigger a data refresh
                    fetchData();
                    updateStatus("Row added", "saved");
                }
            } catch (err) {
                updateStatus("Error adding row", "error");
            }
        });
    }

    // --- Live Data Polling (Simulated Real-time) ---
    async function fetchData() {
        if (isSaving) return; // Don't overwrite while user is typing

        try {
            const response = await fetch(POLL_URL);
            const data = await response.json();

            if (data.ok && data.sheets) {
                updateGrid(data.sheets);
                if (data.last_edited_by_name) {
                    console.log("Last edited by:", data.last_edited_by_name);
                }
            }
        } catch (err) {
            console.warn("Polling error:", err);
        }
    }

    function updateGrid(sheetsData) {
        sheetsData.forEach((sheet, sIdx) => {
            const tbody = document.getElementById(`tbody-${sIdx}`);
            if (!tbody) return;

            // Update existing rows
            sheet.rows.forEach((row, rIdx) => {
                let tr = tbody.querySelector(`tr[data-row-idx="${row.row_index}"]`);
                
                // If row doesn't exist (added by someone else), create it
                if (!tr) {
                    tr = document.createElement("tr");
                    tr.setAttribute("data-row-idx", row.row_index);
                    
                    let html = `<td class="row-num">${row.row_index + 1}</td>`;
                    row.cells.forEach((cellVal, cIdx) => {
                        html += `<td>
                            <div class="cell-editor" contenteditable="true" 
                                 data-sheet-idx="${sIdx}" data-row-idx="${row.row_index}" data-col-idx="${cIdx}">
                                 ${cellVal}
                            </div>
                        </td>`;
                    });
                    tr.innerHTML = html;
                    tbody.appendChild(tr);
                } else {
                    // Update cells if they are not currently focused
                    const cells = tr.querySelectorAll(".cell-editor");
                    row.cells.forEach((cellVal, cIdx) => {
                        const cell = cells[cIdx];
                        if (cell && document.activeElement !== cell) {
                            if (cell.innerText.trim() !== cellVal.toString().trim()) {
                                cell.innerText = cellVal;
                            }
                        }
                    });
                }
            });
        });
    }

    function updateStatus(text, type) {
        saveStatus.innerText = text;
        saveStatus.className = `status-${type}`;
    }

    // Poll every 5 seconds for other users' changes
    setInterval(fetchData, 5000);
});
