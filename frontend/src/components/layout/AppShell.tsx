import { useEffect } from "react";
import { useChatStore } from "../../stores/chatStore";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { sessions, sessionId, loadSessions, selectSession, initSession } = useChatStore();

  useEffect(() => {
    loadSessions().then(() => {
      if (!useChatStore.getState().sessionId) void initSession();
    });
  }, [loadSessions, initSession]);

  return (
    <div className="flex h-screen">
      <aside className="w-64 border-r bg-gray-50 flex flex-col">
        <div className="p-3 border-b flex items-center justify-between">
          <h2 className="font-semibold">对话</h2>
          <button onClick={() => initSession()} className="text-sm px-2 py-1 border rounded">
            + 新建
          </button>
        </div>
        <div className="flex-1 overflow-y-auto">
          {sessions.map((s) => (
            <button
              key={s.id}
              onClick={() => selectSession(s.id)}
              className={`w-full text-left px-3 py-2 text-sm hover:bg-gray-100 ${
                s.id === sessionId ? "bg-blue-50 text-blue-700" : ""
              }`}
            >
              {s.title}
            </button>
          ))}
        </div>
      </aside>
      <main className="flex-1 flex flex-col">{children}</main>
    </div>
  );
}
