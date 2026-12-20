document.querySelector('#uploadForm').addEventListener('submit', async function (event) {
    event.preventDefault();

    const fileInput = document.querySelector('#imageInput');
    const message = document.querySelector('#message');

    if (!fileInput.files.length) {
        message.style.color = 'red';
        message.textContent = 'Please select an image';
        return;
    }

    const formData = new FormData();
    formData.append('image', fileInput.files[0]);

    try {
        const response = await fetch('/image/upload', {
            method: 'POST',
            body: formData
        });
        let data;
        try {
            data = await response.json();
        } catch {
            data = { error: 'The server returned an invalid response' };
        }

        if (response.ok && data.message) {
            message.textContent = data.message;
            message.style.color = 'green';

            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            message.textContent = data.error || 'Upload failed!';
            message.style.color = 'red';
        }
    } catch (error) {
        console.error('Error', error);
        message.textContent = 'Upload failed!';
        message.style.color = 'red';
    }
});

document.querySelectorAll('[data-delete-id]').forEach(button => {
    button.addEventListener('click', async function () {
        const id = this.dataset.deleteId;

        if (!window.confirm('Delete this image?')) {
            return;
        }

        try {
            const response = await fetch(`/image/delete/${id}`, {
                method: 'DELETE'
            });
            const data = await response.json();

            if (response.ok && data.message) {
                document.querySelector(`#image-${id}`).remove();
            } else {
                alert(data.error || 'Delete failed!');
            }
        } catch (error) {
            console.error('Error', error);
            alert('Delete failed!');
        }
    });
});