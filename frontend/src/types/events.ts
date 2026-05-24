export type ServerEvent =
  | { type: "token"; content: string }
  | { type: "reasoning_token"; content: string }
  | { type: "reasoning_done" }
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
  toolCalls?: { id: string; name: string; args: Record<string, unknown> }[];
  toolCallId?: string;
  toolResult?: Record<string, unknown>;
};

export type SessionSummary = { id: string; title: string };
