import { contextBridge, ipcRenderer } from 'electron';
import type { HybridEventHandler, PlanPayload } from '../types/global';

const BACKEND_URL = process.env.ELECTRON_BACKEND_URL ?? 'http://localhost:8000';

function subscribe(projectId: string, handler: HybridEventHandler) {
  const source = new EventSource(`${BACKEND_URL}/api/sync/projects/${projectId}/stream`);
  const forward = (event: MessageEvent) => {
    handler({ event: event.type || 'message', data: event.data as string });
  };
  source.onmessage = forward;
  source.addEventListener('agent', forward);
  source.addEventListener('plugin', forward);
  return () => source.close();
}

contextBridge.exposeInMainWorld('hybridApi', {
  plan: (payload: PlanPayload) => ipcRenderer.invoke('agent:plan', payload),
  history: (projectId: string) => ipcRenderer.invoke('agent:history', projectId),
  subscribe,
});
