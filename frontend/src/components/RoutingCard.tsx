import { getRouteMeta } from "../routes";

interface RoutingCardProps {
  selectedCategory: string;
}

export function RoutingCard({ selectedCategory }: RoutingCardProps) {
  const route = getRouteMeta(selectedCategory);

  return (
    <section className="card" aria-labelledby="routing-heading">
      <p className="card-kicker">Philly311 routing</p>
      <h2 id="routing-heading" className="card-title">
        Where does it go?
      </h2>

      <div className="routing-grid">
        <div className="routing-pair">
          <div>
            <div className="metric-label">311 Category</div>
            <div className="metric-value">{route.label}</div>
          </div>
          <div>
            <div className="metric-label">311 Service Type</div>
            <div className="metric-value">{route.service_name}</div>
          </div>
          <div>
            <div className="metric-label">Responsible Agency</div>
            <div className="metric-value">{route.agency}</div>
          </div>
        </div>

        <p style={{ margin: 0 }}>{route.what_happens_next}</p>

        <div>
          <a
            className="official-cta"
            href={route.official_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open official Philly 311 page →
          </a>
          <p className="muted" style={{ margin: "0.4rem 0 0" }}>
            FixMyBlock does not file this report for you. Confirm the category and finish on
            Philadelphia&apos;s own form.
          </p>
        </div>
      </div>
    </section>
  );
}
