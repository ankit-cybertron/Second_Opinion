import { Link } from "@tanstack/react-router";
import { ArrowUpRight, Clock } from "lucide-react";
import { Button } from "./ui/button";
import { featured } from "@/lib/articles";
import cover from "@/assets/release-gates.jpg";
export function HeroArticle() {
  return (
    <section className="feature-article">
      <img
        className="feature-art"
        src={cover}
        alt="An emerald release gate connecting an architectural stack of white pipeline stages"
      />
      <div className="feature-copy">
        <div className="feature-eyebrow">
          <span className="status-dot" />
          THE FEATURED ESSAY
          <span className="eyebrow-line" />
        </div>
        <span className="category-label">SYSTEMS ARCHITECTURE</span>
        <Link to="/articles/$slug" params={{ slug: featured.slug }}>
          <h1>
            Why High-Velocity
            <br className="desktop-break" /> Engineering Teams Need
            <br className="desktop-break" /> Automated Release Gates
          </h1>
        </Link>
        <p>{featured.excerpt}</p>
        <div className="author-line">
          <span className="avatar avatar-elena">ER</span>
          <div>
            <strong>{featured.author}</strong>
            <span>
              {featured.date}
              <i>·</i>
              <Clock size={12} />
              {featured.readTime} min read
            </span>
          </div>
        </div>
        <Button asChild variant="outline" className="read-essay">
          <Link to="/articles/$slug" params={{ slug: featured.slug }}>
            Read the essay
            <ArrowUpRight />
          </Link>
        </Button>
      </div>
      <span className="feature-index">01 — THE DISPATCH</span>
    </section>
  );
}
