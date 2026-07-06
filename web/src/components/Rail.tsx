import {
  BadgeCheck,
  LayoutDashboard,
  type LucideIcon,
  MessageCircleQuestion,
  PlayCircle,
  ShieldOff,
  Telescope,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { cn } from "../lib/cn";

type Item = { name: string; label: string; to: string; Icon: LucideIcon; end?: boolean };

// The left instrument rail: a thin bezel column of routed nav stops. Teal = active. Only real
// destinations are listed — the Map lives inside Ask, and a Module page is reached contextually
// (click a map node or a citation -> /module/<path>), so neither is a standalone rail stop.
const ITEMS: Item[] = [
  { name: "overview", label: "Overview", to: "/", Icon: LayoutDashboard, end: true },
  { name: "ask", label: "Ask", to: "/ask", Icon: MessageCircleQuestion },
  { name: "proven", label: "Proven", to: "/proven", Icon: BadgeCheck },
  { name: "gaps", label: "Gaps", to: "/gaps", Icon: ShieldOff },
  { name: "atlas", label: "Atlas", to: "/atlas", Icon: Telescope },
  { name: "tour", label: "Tour", to: "/tour", Icon: PlayCircle },
];

export function Rail() {
  return (
    <nav
      aria-label="Views"
      className="hidden w-16 shrink-0 flex-col items-stretch gap-1 border-r border-border-bezel bg-bezel py-3 md:flex"
    >
      {ITEMS.map(({ name, label, to, Icon, end }) => (
        <NavLink
          key={name}
          to={to}
          end={end}
          data-testid={`nav-${name}`}
          className={({ isActive }) =>
            cn(
              "mx-1.5 flex flex-col items-center gap-1 rounded-md px-1 py-2 text-text-faint transition-colors hover:text-text-dim",
              isActive && "bg-verified/10 text-verified",
            )
          }
        >
          <Icon className="size-5" aria-hidden />
          <span className="text-gauge">{label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
