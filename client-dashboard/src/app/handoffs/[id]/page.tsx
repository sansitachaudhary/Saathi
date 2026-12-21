import Link from "next/link";
import { notFound } from "next/navigation";
import HandoffDetail from "@/components/HandoffDetail";
import { getHandoff } from "@/lib/mock-handoffs";

export default async function HandoffPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const handoff = getHandoff(id);
  if (!handoff) notFound();

  return (
    <main style={{ padding: 24 }}>
      <Link href="/handoffs">← All handoffs</Link>
      <HandoffDetail handoff={handoff} />
    </main>
  );
}