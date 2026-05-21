import { ChatPage } from "./pages/ChatPage";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";

export default function App() {
  return (
    <TooltipProvider delayDuration={300}>
      <ChatPage />
      <Toaster position="top-right" richColors />
    </TooltipProvider>
  );
}
