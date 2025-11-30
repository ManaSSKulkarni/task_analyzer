let tasks = [];

// Helper
const $ = id => document.getElementById(id);

// Add single task
$("taskForm").addEventListener("submit", e => {
    e.preventDefault();

    const title = $("title").value.trim();
    const due_date = $("due_date").value || null;
    const estimated_hours = parseFloat($("estimated_hours").value);
    const importance = parseInt($("importance").value);
    const dependencies = $("dependencies").value
        .split(",")
        .map(d => d.trim())
        .filter(d => d);

    const id = title.replace(/\s+/g, "_") + "_" + (tasks.length + 1);

    tasks.push({ id, title, due_date, estimated_hours, importance, dependencies });
    alert("Task added!");
    $("taskForm").reset();
});

// Bulk JSON import
$("importBtn").addEventListener("click", () => {
    const raw = $("jsonInput").value.trim();
    if (!raw) return alert("Paste JSON first!");

    try {
        const arr = JSON.parse(raw);
        if (!Array.isArray(arr)) throw "Not an array";
        tasks.push(...arr);
        alert("Imported!");
        $("jsonInput").value = "";
    } catch {
        alert("Invalid JSON.");
    }
});

// Analyze tasks (show ALL tasks)
$("analyzeBtn").addEventListener("click", async () => {
    if (!tasks.length) return alert("No tasks to analyze!");

    const strategy = $("strategy").value;
    const resultsDiv = $("results");
    resultsDiv.innerHTML = "<p>Analyzing...</p>";

    try {
        const resp = await fetch(`/api/tasks/analyze/?strategy=${strategy}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(tasks)
        });

        if (!resp.ok) {
            const text = await resp.text();
            resultsDiv.innerHTML = `<p style="color:red;">${text}</p>`;
            return;
        }

        const data = await resp.json();
        displayResults(data);      // show all
        displayMatrix(data);

    } catch (err) {
        console.error(err);
        resultsDiv.innerHTML = `<p style="color:red;">Request failed.</p>`;
    }
});

// Suggest tasks (show TOP 3 tasks)
$("suggestBtn").addEventListener("click", async () => {
    const strategy = $("strategy").value;
    const resultsDiv = $("results");
    resultsDiv.innerHTML = "<p>Fetching suggestions...</p>";

    try {
        const resp = await fetch(`/api/tasks/suggest/?strategy=${strategy}`);
        if (!resp.ok) throw "Error fetching suggestions";

        let data = await resp.json();
        data = data.slice(0, 3);  // show only top 3

        displayResults(data);
        displayMatrix(data);

    } catch (err) {
        console.error(err);
        resultsDiv.innerHTML = `<p style="color:red;">Request failed.</p>`;
    }
});

// All Tasks
function displayResults(data) {
    const div = $("results");
    div.innerHTML = "";

    data.forEach(t => {
        const card = document.createElement("div");
        card.className = "task-card";
        card.innerHTML = `
            <h3>${t.title} <span style="color:${t.score>=75?'red':t.score>=50?'orange':'green'}">[Score: ${t.score}]</span></h3>
            <p><strong>Due:</strong> ${t.due_date||"None"} | <strong>Hours:</strong> ${t.estimated_hours} | <strong>Importance:</strong> ${t.importance} | <strong>Deps:</strong> ${t.dependencies.join(", ")||"None"}</p>
            <details>
                <summary>Score Breakdown</summary>
                <pre>${JSON.stringify(t.components,null,2)}</pre>
            </details>
        `;
        div.appendChild(card);
    });
}

// Eisen Hower Matrix View
function displayMatrix(data) {
    const quadrants = {
        Q1: $("Q1"), // Urgent & Important
        Q2: $("Q2"), // Urgent & Not Important
        Q3: $("Q3"), // Not Urgent & Important
        Q4: $("Q4"), // Not Urgent & Not Important
    };

    // Clear previous
    Object.values(quadrants).forEach(q => q.innerHTML = "");

    data.forEach(t => {
        const urgency = parseFloat(t.components.urgency);      // ensure number
        const importance = parseFloat(t.components.importance);

        let quadrant;
        if (urgency >= 0.5 && importance >= 0.5) quadrant = "Q1";
        else if (urgency >= 0.5 && importance < 0.5) quadrant = "Q2";
        else if (urgency < 0.5 && importance >= 0.5) quadrant = "Q3";
        else quadrant = "Q4";

        const el = document.createElement("div");
        el.textContent = t.title;
        el.style.position = "absolute";

        // Random placement inside quadrant with proper bounds
        const qDiv = quadrants[quadrant];
        const rect = qDiv.getBoundingClientRect();
        const w = qDiv.clientWidth - 60; // leave margin
        const h = qDiv.clientHeight - 20;
        el.style.left = Math.random() * w + "px";
        el.style.top = Math.random() * h + "px";

        el.style.background = "#f0f0f0";
        el.style.padding = "2px 5px";
        el.style.borderRadius = "4px";
        el.style.fontSize = "0.8em";
        el.style.whiteSpace = "nowrap";

        qDiv.appendChild(el);
    });
}

