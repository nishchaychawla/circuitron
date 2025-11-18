const PROJECT_ID = 'demo-project';

const form = document.querySelector('form');
const input = document.getElementById('prompt-input') as HTMLTextAreaElement;
const log = document.getElementById('log');
const historyList = document.getElementById('history');

async function submitPrompt(event: SubmitEvent) {
  event.preventDefault();
  if (!input?.value) {
    return;
  }
  const payload = { project_id: PROJECT_ID, prompt: input.value, context_snapshot: {} };
  const response = await window.hybridApi.plan(payload);
  appendLog('agent', JSON.stringify(response));
  input.value = '';
}

function appendLog(source: string, message: string) {
  if (!log) return;
  const row = document.createElement('div');
  row.className = `log-entry log-entry--${source}`;
  row.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
  log.prepend(row);
}

async function loadHistory() {
  const history = await window.hybridApi.history(PROJECT_ID);
  if (!Array.isArray(history) || !historyList) return;
  historyList.innerHTML = '';
  history.forEach((item: any) => {
    const li = document.createElement('li');
    li.textContent = `${item.stage}: ${item.message}`;
    historyList.appendChild(li);
  });
}

window.hybridApi.subscribe(PROJECT_ID, (event) => {
  try {
    const parsed = JSON.parse(event.data);
    appendLog(event.event, JSON.stringify(parsed));
  } catch (err) {
    appendLog('event', String(event.data));
  }
  loadHistory();
});

form?.addEventListener('submit', submitPrompt);
loadHistory();
