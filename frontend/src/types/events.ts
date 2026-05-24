export type PlanStep = { description: string; tool_hint?: string | null };
export type Plan = { rationale: string; steps: PlanStep[] };

export type ServerEvent =
  | { type: "token"; content: string }
  | { type: "reasoning_token"; content: string }
  | { type: "reasoning_done" }
  | { type: "plan"; plan: Plan }
  | { type: "tool_call"; id: string; name: string; args: Record<string, unknown> }
  | { type: "tool_result"; id: string; result: Record<string, unknown>; error?: string }
  | { type: "message_done" }
  | { type: "error"; message: string }
  | { type: "done" };

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  reasoning?: string;
  plan?: Plan;
  toolCalls?: { id: string; name: string; args: Record<string, unknown> }[];
  toolCallId?: string;
  toolResult?: Record<string, unknown>;
};

export type SessionSummary = { id: string; title: string };
