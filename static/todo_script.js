function addTask() {
    const input = document.getElementById("taskInput");
    const task = input.value.trim();
    if (task === "") return;
    fetch("/todo/add_task", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task: task })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status !== "success") return;
        input.value = "";
        loadTasks();
    });
}

function loadTasks() {
    fetch("/todo/get_tasks")
        .then(response => response.json())
        .then(tasks => {
            const list = document.getElementById("taskList");
            list.innerHTML = "";
            tasks.forEach(task => createTaskElement(task.id, task.task));
        });
}

function deleteTask(id) {
    fetch("/todo/delete_task", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: id })
    })
    .then(() => loadTasks());
}

function updateTask(id, taskText) {
    const updatedTask = window.prompt("Update task:", taskText);
    if (!updatedTask || updatedTask.trim() === "") return;
    fetch("/todo/update_task", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: id, task: updatedTask.trim() })
    })
    .then(() => loadTasks());
}

function createTaskElement(id, taskText) {
    const list = document.getElementById("taskList");
    const li = document.createElement("li");
    li.textContent = taskText + " ";
    li.classList.add("task-item");
    const editButton = document.createElement("button");
    editButton.textContent = "Edit";
    editButton.onclick = () => updateTask(id, taskText);
    li.appendChild(editButton);
    const deleteButton = document.createElement("button");
    deleteButton.textContent = "Delete";
    deleteButton.onclick = () => deleteTask(id);
    li.appendChild(deleteButton);
    list.appendChild(li);
}

document.addEventListener("DOMContentLoaded", loadTasks);