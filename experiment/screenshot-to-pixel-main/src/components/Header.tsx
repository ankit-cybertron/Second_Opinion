import { Link, useRouterState } from "@tanstack/react-router";
import { ArrowUpRight, Radio, ShieldCheck } from "lucide-react";
import { Button } from "./ui/button";

export function Header({ onSubscribe }: { onSubscribe: () => void }) {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  return (
    <header className="publication-header">
      <Link to="/" className="brand">
        <span className="brand-name">
          <Radio size={23} />
          The Dispatch<span className="brand-dot">.</span>
        </span>
        <span className="brand-subtitle">Engineering & Product Essays</span>
      </Link>
      <nav aria-label="Main navigation">
        <Link
          to="/"
          className={pathname === "/" || pathname.startsWith("/articles") ? "nav-active" : ""}
        >
          Articles
        </Link>
        <Link to="/topics" className={pathname === "/topics" ? "nav-active" : ""}>
          Topics
        </Link>
        <Link to="/about" className={pathname === "/about" ? "nav-active" : ""}>
          About
        </Link>
        <Link
          to="/gate"
          className="inline-flex items-center gap-1.5 rounded-full border border-sky-400/50 bg-sky-50 px-3 py-1 text-xs font-bold text-sky-800 shadow-xs hover:bg-sky-100 transition"
        >
          <ShieldCheck size={14} className="text-sky-600" />
          Deploy Gate
        </Link>
        <Button onClick={onSubscribe}>
          Subscribe
          <ArrowUpRight />
        </Button>
      </nav>
    </header>
  );
}
