import { create } from "zustand";
import { api } from "../api/client";
import { streamChat } from "../api/chatStream";
import type { ChatMessage, Plan, SessionSummary } from "../types/events";

type RawMessage = {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_calls?: { id: string; name: string; args: Record<string, unknown> }[] | null;
  tool_call_id?: string | null;
  reasoning?: string | null;
  plan?: Plan | null;
};

type State = {
  sessionId: string | null;
  sessions: SessionSummary[];
  messages: ChatMessage[];
  isStreaming: boolean;
  abortController: AbortController | null;
  initSession: () => Promise<void>;
  loadSessions: () => Promise<void>;
  selectSession: (id: string) => Promise<void>;
  deleteSession: (id: string) => Promise<void>;
  send: (text: string) => Promise<void>;
  cancel: () => void;
};

export const useChatStore = create<State>((set, get) => ({
  sessionId: null,
  sessions: [],
  messages: [],
  isStreaming: false,
  abortController: null,

  cancel() {
    const ctrl = get().abortController;
    if (ctrl) ctrl.abort();
    set({ isStreaming: false, abortController: null });
  },

  async loadSessions() {
    const sessions = await api<SessionSummary[]>("/api/sessions");
    set({ sessions });
  },

  async initSession() {
    const s = await api<SessionSummary>("/api/sessions", { method: "POST" });
    set({ sessionId: s.id, messages: [] });
    await get().loadSessions();
  },

  async selectSession(id) {
    const msgs = await api<RawMessage[]>(`/api/sessions/${id}/messages`);
    const mapped: ChatMessage[] = msgs.map((m) => {
      let toolResult: Record<string, unknown> | undefined;
      if (m.role === "tool" && m.content) {
        try { toolResult = JSON.parse(m.content) as Record<string, unknown>; }
        catch { /* leave as raw text */ }
      }
      return {
        id: m.id,
        role: m.role,
        content: m.content,
        toolCalls: m.tool_calls ?? undefined,
        toolCallId: m.tool_call_id ?? undefined,
        reasoning: m.reasoning ?? undefined,
        plan: m.plan ?? undefined,
        toolResult,
      };
    });
    set({ sessionId: id, messages: mapped });
  },

  async deleteSession(id) {
    await api(`/api/sessions/${id}`, { method: "DELETE" });
    await get().loadSessions();
    const state = get();
    if (state.sessionId !== id) return;
    // Currently-selected was deleted — fall back to most recent remaining or clear.
    if (state.sessions.length > 0) {
      await get().selectSession(state.sessions[0].id);
    } else {
      set({ sessionId: null, messages: [] });
    }
  },

  async send(text) {
    const sid = get().sessionId;
    if (!sid) throw new Error("no session");
    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: "user", content: text };
    const controller = new AbortController();
    set((s) => ({ messages: [...s.messages, userMsg], isStreaming: true, abortController: controller }));

    let assistant: ChatMessage = { id: crypto.randomUUID(), role: "assistant", content: "" };
    set((s) => ({ messages: [...s.messages, assistant] }));

    try {
      for await (const ev of streamChat(sid, text, controller.signal)) {
        if (ev.type === "token") {
          assistant = { ...assistant, content: assistant.content + ev.content };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        } else if (ev.type === "reasoning_token") {
          assistant = {
            ...assistant,
            reasoning: (assistant.reasoning ?? "") + ev.content,
          };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        } else if (ev.type === "reasoning_done") {
          // no-op: reasoning stream marker
        } else if (ev.type === "plan") {
          assistant = { ...assistant, plan: ev.plan };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        } else if (ev.type === "tool_call") {
          assistant = {
            ...assistant,
            toolCalls: [...(assistant.toolCalls ?? []), { id: ev.id, name: ev.name, args: ev.args }],
          };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        } else if (ev.type === "tool_result") {
          const tool: ChatMessage = {
            id: crypto.randomUUID(),
            role: "tool",
            content: JSON.stringify(ev.result),
            toolCallId: ev.id,
            toolResult: ev.result,
          };
          set((s) => ({ messages: [...s.messages, tool] }));
          assistant = { id: crypto.randomUUID(), role: "assistant", content: "" };
          set((s) => ({ messages: [...s.messages, assistant] }));
        } else if (ev.type === "error") {
          assistant = { ...assistant, content: assistant.content + `\n\n[错误: ${ev.message}]` };
          set((s) => ({
            messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
          }));
        }
      }
    } catch (err) {
      if ((err as Error)?.name === "AbortError") {
        assistant = {
          ...assistant,
          content: assistant.content + (assistant.content ? "\n\n" : "") + "_[已中止]_",
        };
        set((s) => ({
          messages: s.messages.map((m) => (m.id === assistant.id ? assistant : m)),
        }));
      } else {
        throw err;
      }
    } finally {
      set({ isStreaming: false, abortController: null });
    }
  },
}));
