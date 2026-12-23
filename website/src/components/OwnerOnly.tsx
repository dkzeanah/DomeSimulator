import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { useSession } from '../lib/session';

export default function OwnerOnly({ children }: { children: ReactNode }) {
  const { me } = useSession();
  if (me?.role !== 'admin') return <div className="mx-auto max-w-xl px-4 py-16">
    <h1 className="text-3xl font-bold">Owner workspace</h1>
    <p className="muted mt-3">Sign in with your owner account to open this app.</p>
    <Link className="btn mt-5" to="/account">Sign in</Link>
  </div>;
  return <>{children}</>;
}
