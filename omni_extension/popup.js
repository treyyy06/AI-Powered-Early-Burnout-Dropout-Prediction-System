document.getElementById('openDashboard').addEventListener('click', () => {
    chrome.tabs.create({ url: 'http://127.0.0.1:5000/dashboard' });
});
