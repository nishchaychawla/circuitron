import path from 'node:path';
import { app, BrowserWindow, ipcMain } from 'electron';

const BACKEND_URL = process.env.ELECTRON_BACKEND_URL ?? 'http://localhost:8000';

async function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, '..', 'preload', 'index.js'),
    },
  });

  await win.loadFile(path.join(__dirname, '..', 'renderer', 'index.html'));
}

ipcMain.handle('agent:plan', async (_event, payload) => {
  const response = await fetch(`${BACKEND_URL}/api/llm/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(`Backend error: ${response.status}`);
  }
  return response.json();
});

ipcMain.handle('agent:history', async (_event, projectId: string) => {
  const response = await fetch(`${BACKEND_URL}/api/llm/projects/${projectId}/history`);
  if (!response.ok) {
    throw new Error(`Backend error: ${response.status}`);
  }
  return response.json();
});

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', async () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    await createWindow();
  }
});
