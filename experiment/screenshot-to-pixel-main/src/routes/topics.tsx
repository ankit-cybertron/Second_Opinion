import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { articles, topics, featured } from "@/lib/articles";
import { ArticleGrid } from "@/components/ArticleGrid";
import { Button } from "@/components/ui/button";
export const Route = createFileRoute("/topics")({
  component: Topics,
  head: () => ({
    meta: [
      { title: "Topics — The Dispatch" },
      {
        name: "description",
        content: "Explore systems architecture, data integrity, experiments, and product thinking.",
      },
      { property: "og:title", content: "Topics — The Dispatch" },
      { property: "og:description", content: "Find your next idea, one topic at a time." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
});
function Topics() {
  const [selected, setSelected] = useState("All articles");
  return (
    <section className="content-page">
      <span className="section-kicker">FOLLOW YOUR CURIOSITY</span>
      <h1>Explore the topics.</h1>
      <p className="page-intro">From the details that matter to the bigger picture.</p>
      <div className="topics-list">
        {topics.map((t) => (
          <Button
            key={t}
            variant={selected === t ? "default" : "outline"}
            onClick={() => setSelected(t)}
          >
            {t}
          </Button>
        ))}
      </div>
      <ArticleGrid
        articles={[featured, ...articles].filter(
          (a) => selected === "All articles" || a.category === selected,
        )}
      />
    </section>
  );
}
