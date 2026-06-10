"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  PlusCircle,
  Search,
  Bell,
  MessageSquare,
  ArrowRight,
} from "lucide-react";
import { useRouter } from "next/navigation";

const actions = [
  {
    label: "New Trade",
    icon: PlusCircle,
    href: "/trades",
    color: "text-buy",
    bg: "bg-buy/10",
  },
  {
    label: "Search Stock",
    icon: Search,
    href: "#",
    color: "text-accent_blue",
    bg: "bg-accent_blue/10",
  },
  {
    label: "Create Alert",
    icon: Bell,
    href: "#",
    color: "text-yellow-500",
    bg: "bg-yellow-500/10",
  },
  {
    label: "AI Chat",
    icon: MessageSquare,
    href: "/chat",
    color: "text-purple-500",
    bg: "bg-purple-500/10",
  },
];

export function QuickActions() {
  const router = useRouter();

  return (
    <Card className="border-border/50">
      <CardContent className="p-4">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {actions.map((action) => (
            <Button
              key={action.label}
              variant="ghost"
              className="h-auto flex-col gap-2 p-4 hover:bg-accent/50"
              onClick={() => {
                if (action.href !== "#") router.push(action.href);
              }}
            >
              <div
                className={`h-10 w-10 rounded-full ${action.bg} flex items-center justify-center`}
              >
                <action.icon className={`h-5 w-5 ${action.color}`} />
              </div>
              <span className="text-xs font-medium text-foreground">
                {action.label}
              </span>
            </Button>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
