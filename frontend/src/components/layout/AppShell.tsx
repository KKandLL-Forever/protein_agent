import { useEffect, useState } from "react";
import { Menu } from "lucide-react";
import { toast } from "sonner";
import { useChatStore } from "../../stores/chatStore";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { Sheet, SheetContent, SheetTrigger, SheetTitle } from "@/components/ui/sheet";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";

function SidebarContent({ onItemClick }: { onItemClick?: () => void }) {
  const sessions = useChatStore((s) => s.sessions);
  const sessionId = useChatStore((s) => s.sessionId);
  const selectSession = useChatStore((s) => s.selectSession);
  const initSession = useChatStore((s) => s.initSession);
  const deleteSession = useChatStore((s) => s.deleteSession);
  const [pendingDelete, setPendingDelete] = useState<{ id: string; title: string } | null>(null);

  const handleSelect = async (id: string) => {
    await selectSession(id);
    onItemClick?.();
  };

  const handleNew = async () => {
    await initSession();
    onItemClick?.();
  };

  const confirmDelete = async () => {
    if (!pendingDelete) return;
    const target = pendingDelete;
    setPendingDelete(null);
    try {
      await deleteSession(target.id);
      toast.success("会话已删除");
    } catch {
      toast.error("删除失败");
    }
  };

  return (
    <>
      <div className="p-3 border-b flex items-center justify-between">
        <h2 className="font-semibold">对话</h2>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button size="sm" variant="outline" onClick={handleNew}>
              + 新建
            </Button>
          </TooltipTrigger>
          <TooltipContent>开启一个新对话</TooltipContent>
        </Tooltip>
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
              onClick={() => handleSelect(s.id)}
              className="flex-1 text-left truncate"
              title={s.title}
            >
              {s.title}
            </button>
            <Tooltip>
              <TooltipTrigger asChild>
                <button
                  onClick={() => setPendingDelete({ id: s.id, title: s.title })}
                  className="ml-2 text-xs text-muted-foreground opacity-0 group-hover:opacity-100 hover:text-destructive"
                >
                  ✕
                </button>
              </TooltipTrigger>
              <TooltipContent>删除此会话</TooltipContent>
            </Tooltip>
          </div>
        ))}
      </div>

      <AlertDialog open={pendingDelete !== null} onOpenChange={(open) => { if (!open) setPendingDelete(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>删除会话?</AlertDialogTitle>
            <AlertDialogDescription>
              将永久删除「{pendingDelete?.title}」及其全部消息记录,无法恢复。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>取消</AlertDialogCancel>
            <AlertDialogAction
              onClick={confirmDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              删除
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const loadSessions = useChatStore((s) => s.loadSessions);
  const [mobileOpen, setMobileOpen] = useState(false);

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

  return (
    <div className="flex h-screen">
      {/* Desktop sidebar: visible on lg+ */}
      <aside className="hidden lg:flex w-64 border-r bg-muted/40 flex-col">
        <SidebarContent />
      </aside>

      {/* Mobile hamburger + sheet drawer */}
      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
        <SheetTrigger asChild>
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden fixed top-3 left-3 z-40"
          >
            <Menu className="h-5 w-5" />
          </Button>
        </SheetTrigger>
        <SheetContent side="left" className="p-0 w-64 flex flex-col">
          <SheetTitle className="sr-only">对话列表</SheetTitle>
          <SidebarContent onItemClick={() => setMobileOpen(false)} />
        </SheetContent>
      </Sheet>

      <main className="flex-1 flex flex-col">{children}</main>
    </div>
  );
}
