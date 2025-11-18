export type PlanPayload = {
  project_id: string;
  prompt: string;
  context_snapshot?: Record<string, unknown>;
};

export type ProjectEvent = {
  event: string;
  data: string;
};

export type HybridEventHandler = (payload: ProjectEvent) => void;

declare global {
  interface Window {
    hybridApi: {
      plan(payload: PlanPayload): Promise<unknown>;
      subscribe(projectId: string, handler: HybridEventHandler): () => void;
    };
  }
}

export {};
