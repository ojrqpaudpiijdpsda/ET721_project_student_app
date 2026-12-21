function showTaskMessage(message) {
    document.getElementById("taskMessage").textContent = message;
}

async function readTaskResponse(response) {
    let data;
    try {
        data = await response.json();
    } catch {
        throw new Error("The server returned an invalid response.");
    }

    if (!response.ok) {
        throw new Error(data.error || "The request could not be completed.");
    }

    return data;
}

async function addTask() {
    const input = document.getElementById("taskInput");
    const task = input.value.trim();
    if (!task) {
        showTaskMessage("Enter a task before adding it.");
        return;
    }

    try {
        const response = await fetch("/todo/add_task", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ task })
        });
        await readTaskResponse(response);
        input.value = "";
        showTaskMessage("");
        await loadTasks();
    } catch (error) {
        showTaskMessage(error.message);
    }
}

async function loadTasks() {
    try {
        const response = await fetch("/todo/get_tasks");
        const tasks = await readTaskResponse(response);
        if (!Array.isArray(tasks)) {
            throw new Error("The server returned an invalid task list.");
        }

        const list = document.getElementById("taskList");
        list.replaceChildren();
        tasks.forEach(task => createTaskElement(task.id, task.task));
    } catch (error) {
        showTaskMessage(error.message);
    }
}

async function deleteTask(id) {
    try {
        const response = await fetch("/todo/delete_task", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id })
        });
        await readTaskResponse(response);
        await loadTasks();
    } catch (error) {
        showTaskMessage(error.message);
    }
}

async function updateTask(id, taskText) {
    const updatedTask = window.prompt("Update task:", taskText);
    if (updatedTask === null || !updatedTask.trim()) return;

    try {
        const response = await fetch("/todo/update_task", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id, task: updatedTask.trim() })
        });
        await readTaskResponse(response);
        await loadTasks();
    } catch (error) {
        showTaskMessage(error.message);
    }
}

function createTaskElement(id, taskText) {
    const list = document.getElementById("taskList");
    const item = document.createElement("li");
    item.textContent = taskText + " ";
    item.classList.add("task-item");

    const editButton = document.createElement("button");
    editButton.textContent = "Edit";
    editButton.onclick = () => updateTask(id, taskText);
    item.appendChild(editButton);

    const deleteButton = document.createElement("button");
    deleteButton.textContent = "Delete";
    deleteButton.onclick = () => deleteTask(id);
    item.appendChild(deleteButton);
    list.appendChild(item);
}

document.addEventListener("DOMContentLoaded", loadTasks);
