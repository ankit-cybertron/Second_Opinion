import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowUpRight } from "lucide-react";
import { Button } from "@/components/ui/button";
export const Route = createFileRoute("/about")({
  component: About,
  head: () => ({
    meta: [
      { title: "About — The Dispatch" },
      {
        name: "description",
        content:
          "An independent publication for people who care about building better products and systems.",
      },
      { property: "og:title", content: "About — The Dispatch" },
      { property: "og:description", content: "Independent thinking. Better engineering." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
});
function About() {
  return (
    <section className="content-page about-page">
      <span className="section-kicker">THE PEOPLE BEHIND THE IDEAS</span>
      <h1>
        Independent thinking.
        <br />
        Better engineering.
      </h1>
      <p className="page-intro">
        The Dispatch is a publication for people who build—and people who never stop asking why.
      </p>
      <div className="about-prose">
        <p>
          We write about the systems behind the software, the decisions behind the products, and the
          small things that make a big difference. No growth hacks. No breathless predictions. Just
          useful ideas, carefully considered.
        </p>
        <h2>Written by builders, for builders.</h2>
        <p>
          Our contributors are engineers, designers, and product thinkers who share what they’ve
          learned in the work itself. We believe that good engineering starts with curiosity, and
          that the best ideas deserve room to breathe.
        </p>
        <div className="contributor-list">
          {[
            ["ER", "Elena Rostova", "Systems & engineering"],
            ["MC", "Marcus Chen", "Data & infrastructure"],
            ["JO", "James Okafor", "Distributed systems"],
            ["SA", "Sofia Anders", "Design & product"],
          ].map(([initials, name, role]) => (
            <div key={name}>
              <span className="avatar">{initials}</span>
              <strong>{name}</strong>
              <span>{role}</span>
            </div>
          ))}
        </div>
        <Button asChild variant="outline">
          <Link to="/">
            Explore the essays
            <ArrowUpRight />
          </Link>
        </Button>
      </div>
    </section>
  );
}
