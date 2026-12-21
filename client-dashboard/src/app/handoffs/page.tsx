import HandoffTable from "@/components/HandoffTable";
import { mockHandoffs } from "@/lib/mock-handoffs";

export default function HandoffsPage() {
  return (
    <main style={{ padding: 24 }}>
      <h1>Handoffs</h1>
      <HandoffTable handoffs={mockHandoffs} />
    </main>
  );
}