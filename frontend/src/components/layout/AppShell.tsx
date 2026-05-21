import { useEffect } from "react";
import { useChatStore } from "../../stores/chatStore";
import { Button } from "@/components/ui/button";

export function AppShell({ children }: { children: React.ReactNode }) {
  const sessions = useChatStore((s) => s.sessions);
  const sessionId = useChatStore((s) => s.sessionId);
  const loadSessions = useChatStore((s) => s.loadSessions);
  const selectSession = useChatStore((s) => s.selectSession);
  const initSession = useChatStore((s) => s.initSession);
  const deleteSession = useChatStore((s) => s.deleteSession);

  useEffect(() => {
    void loadSessions().then(() => {
      const state = useChatStore.getState();
      if (state.sessionId) return;
      if (state.sessions.length > 0) {
        void state.selectSession(state.sessions[0].id);
      } else {
        void state.initSession();
      }
    });
  }, [loadSessions]);

  const onDelete = async (id: string, title: string) => {
    if (!window.confirm(`删除会话「${title}」?`)) return;
    await deleteSession(id);
  };

  return (
    <div className="flex h-screen">
      <aside className="w-64 border-r bg-muted/40 flex flex-col">
        <div className="p-3 border-b flex items-center justify-between">
          <h2 className="font-semibold">对话</h2>
          <Button size="sm" variant="outline" onClick={() => initSession()}>
            + 新建
          </Button>
        </div>
        <div className="flex-1 overflow-y-auto">
          {sessions.map((s) => (
            <div
              key={s.id}
              className={`group flex items-center w-full px-3 py-2 text-sm hover:bg-accent ${
                s.id === sessionId ? "bg-accent text-accent-foreground" : ""
              }`}
            >
              <button
                onClick={() => selectSession(s.id)}
                className="flex-1 text-left truncate"
                title={s.title}
              >
                {s.title}
              </button>
              <button
                onClick={() => onDelete(s.id, s.title)}
                className="ml-2 text-xs text-muted-foreground opacity-0 group-hover:opacity-100 hover:text-destructive"
                title="删除会话"
              >
                ✕
              </button>
            </div>
          ))}
        </div>
      </aside>
      <main className="flex-1 flex flex-col">{children}</main>
    </div>
  );
}
