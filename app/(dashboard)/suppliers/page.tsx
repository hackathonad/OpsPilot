"use client";

import { useEffect, useState } from "react";
import { PageHeader } from "@/components/common/PageHeader";
import { Building2, Star, Clock, CreditCard, Package, Mail, Phone, MapPin } from "lucide-react";
import { cn } from "@/lib/utils";
import { dealerService } from "@/services/dealerService";
import type { DealerWithInventory } from "@/types/inventory";
import { getStatusLabel, getStatusColor, getStatusDot, getReliabilityColor, formatCurrency } from "@/utils/stockStatus";

function DealerCard({ dealer }: { dealer: DealerWithInventory }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="glass rounded-xl border border-white/5 hover:border-white/10 transition-all overflow-hidden">
      {/* Header */}
      <div
        className="p-5 cursor-pointer"
        onClick={() => setExpanded((e) => !e)}
      >
        <div className="flex items-start gap-4">
          {/* Avatar */}
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-500/20 to-violet-500/20 border border-white/10 flex items-center justify-center flex-shrink-0">
            <Building2 className="w-5 h-5 text-indigo-400" />
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-0.5">
              <h3 className="font-semibold text-foreground truncate">{dealer.name}</h3>
              <code className="text-xs bg-white/5 px-1.5 py-0.5 rounded text-muted-foreground flex-shrink-0">
                {dealer.dealer_code}
              </code>
            </div>
            <p className="text-xs text-muted-foreground truncate">{dealer.products_supplied}</p>
            <div className="flex items-center gap-3 mt-2">
              {/* Reliability */}
              <span className={cn("flex items-center gap-1 text-xs font-medium", getReliabilityColor(dealer.reliability_score ?? 0))}>
                <Star className="w-3 h-3" />
                {dealer.reliability_score?.toFixed(1)}
              </span>
              {/* Lead time */}
              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="w-3 h-3" />
                {dealer.avg_lead_time_days}d lead
              </span>
              {/* Payment terms */}
              <span className="flex items-center gap-1 text-xs text-muted-foreground">
                <CreditCard className="w-3 h-3" />
                {dealer.payment_terms}
              </span>
              {/* Products count */}
              <span className="flex items-center gap-1 text-xs text-muted-foreground ml-auto">
                <Package className="w-3 h-3" />
                {dealer.inventory_items.length} products
              </span>
            </div>
          </div>
        </div>

        {/* Contact strip */}
        <div className="flex flex-wrap gap-3 mt-3 pt-3 border-t border-white/5">
          {dealer.contact_email && (
            <a href={`mailto:${dealer.contact_email}`}
              className="flex items-center gap-1.5 text-xs text-indigo-400 hover:underline"
              onClick={(e) => e.stopPropagation()}>
              <Mail className="w-3 h-3" />
              {dealer.contact_email}
            </a>
          )}
          {dealer.phone && (
            <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <Phone className="w-3 h-3" />
              {dealer.phone}
            </span>
          )}
          {dealer.city && (
            <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <MapPin className="w-3 h-3" />
              {dealer.city}
            </span>
          )}
        </div>
      </div>

      {/* Expanded products list */}
      {expanded && dealer.inventory_items.length > 0 && (
        <div className="border-t border-white/5 bg-white/2">
          <div className="px-5 py-3">
            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
              Products Supplied
            </p>
            <div className="space-y-2">
              {dealer.inventory_items.map((item) => (
                <div key={item.id}
                  className="flex items-center justify-between gap-3 py-1.5 border-b border-white/5 last:border-0">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className={cn(
                      "w-1.5 h-1.5 rounded-full flex-shrink-0",
                      getStatusDot(item.status)
                    )} />
                    <div className="min-w-0">
                      <p className="text-sm text-foreground/90 truncate">{item.product_name}</p>
                      <p className="text-xs text-muted-foreground">{item.sku}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span className={cn(
                      "text-xs px-1.5 py-0.5 rounded-full border",
                      getStatusColor(item.status)
                    )}>
                      {getStatusLabel(item.status)}
                    </span>
                    <span className="text-xs text-muted-foreground">{item.available_stock} avail.</span>
                    <span className="text-xs font-medium text-foreground/80">{formatCurrency(item.unit_price)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function SkeletonCard() {
  return (
    <div className="glass rounded-xl border border-white/5 p-5">
      <div className="flex gap-4">
        <div className="skeleton w-12 h-12 rounded-xl flex-shrink-0" />
        <div className="flex-1 space-y-2">
          <div className="skeleton h-4 w-40 rounded" />
          <div className="skeleton h-3 w-64 rounded" />
          <div className="skeleton h-3 w-32 rounded mt-2" />
        </div>
      </div>
    </div>
  );
}

export default function SuppliersPage() {
  const [dealers, setDealers] = useState<DealerWithInventory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    dealerService.getDealers().then(async (list) => {
      // Fetch each dealer with inventory
      const withInv = await Promise.all(
        list.map((d) => dealerService.getDealerById(d.id))
      );
      setDealers(withInv);
      setLoading(false);
    }).catch((e) => {
      setError(e?.message ?? "Failed to load dealers. Is the backend running?");
      setLoading(false);
    });
  }, []);

  return (
    <>
      <PageHeader
        title="Suppliers"
        description="Manage dealer profiles, view their supplied products, lead times, reliability scores, and payment terms."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Suppliers" }]}
      />

      {error && (
        <div className="mb-4 p-4 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-400 text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {loading
          ? Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)
          : dealers.map((dealer) => (
            <DealerCard key={dealer.id} dealer={dealer} />
          ))
        }
        {!loading && dealers.length === 0 && !error && (
          <div className="col-span-2 text-center py-16 text-muted-foreground">
            <Building2 className="w-8 h-8 mx-auto mb-3 opacity-30" />
            <p>No dealers found. Seed the database first.</p>
          </div>
        )}
      </div>
    </>
  );
}
