// The owner's pages, one row of links, with the count of unread notices on Automations.

import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { api } from "../lib/api";
import { useSession } from '../lib/session';

const PAGES: [string, string][] = [
  ['/admin/apps', 'Your apps'],
  ['/admin/inbox', 'Inbox'],
  ['/admin/books', 'Books'],
  ["/admin/studio", "Studio"],
  ["/admin/projects", "Projects"],
  ["/admin/ai", "AI prompts"],
  ["/admin/club", "Club posts"],
  ["/admin/coaching", "Coaching"],
  ["/admin/stories", "Stories"],
  ["/admin", "Backers and orders"],
  ["/admin/analytics", "Analytics"],
  ["/admin/list", "The list and email"],
  ["/admin/users", "Members"],
  ["/admin/ops", "Automations"],
  ["/admin/agents", "Agents and keys"],
  ["/admin/tools", "Tools and releases"],
];

export default function AdminNav() {
  const { me } = useSession();
  const [unread, setUnread] = useState(0);
  useEffect(() => { api<{ unread: number }>("/admin/notices/unread").then((r) => setUnread(r.unread)).catch(() => undefined); }, []);
  const cls = ({ isActive }: { isActive: boolean }) => `btn-ghost !py-1.5 !px-3 ${isActive ? "accent font-semibold" : ""}`;
  return (
    <nav className="flex flex-wrap gap-2 text-sm" aria-label="Admin pages">
      {PAGES.filter(([to]) => !['/admin/apps','/admin/inbox','/admin/books','/admin/list','/admin/ai','/admin/club','/admin/coaching'].includes(to) || me?.role === 'admin').map(([to, label]) => (
        <NavLink key={to} end to={to} className={cls}>
          {label}{to === "/admin/ops" && unread > 0 && <span className="ml-1.5 rounded-full px-1.5 text-xs font-semibold" style={{ background: "var(--accent)", color: "var(--bg)" }}>{unread}</span>}
        </NavLink>
      ))}
    </nav>
  );
}
