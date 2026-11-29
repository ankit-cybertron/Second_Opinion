import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { ArrowDown, Search, SlidersHorizontal } from "lucide-react";
import { HeroArticle } from "@/components/HeroArticle";
import { ArticleGrid } from "@/components/ArticleGrid";
import { Button } from "@/components/ui/button";
import { articles, topics } from "@/lib/articles";

// The home route ships no og:image, so serve-time hosting can inject the
// project's social preview (explicit og:image or latest screenshot).
export const Route = createFileRoute("/")({
  component: Index,
  head: () => ({
    meta: [
      { title: "The Dispatch — Engineering & Product Essays" },
      {
        name: "description",
        content:
          "Thoughtful essays on engineering, product, and the systems behind them. Read the latest from The Dispatch.",
      },
      { property: "og:title", content: "The Dispatch — Engineering & Product Essays" },
      {
        property: "og:description",
        content: "Independent thinking. Better engineering. Essays for the curious.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
});

// IMPORTANT: Replace this placeholder. See ./README.md for routing conventions.
function Index() {
  const [topic, setTopic] = useState("All articles");
  const [search, setSearch] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [sort, setSort] = useState("newest");
  const filtered = articles.filter(
    (a) =>
      (topic === "All articles" || a.category === topic) &&
      `${a.title} ${a.excerpt}`.toLowerCase().includes(search.toLowerCase()),
  );
  const sorted =
    sort === "popular"
      ? [...filtered].sort((a, b) => parseFloat(b.views) - parseFloat(a.views))
      : filtered;
  return (
    <>
      <HeroArticle />
      <section className="latest-section">
        <div className="section-heading">
          <div>
            <span className="section-kicker">FROM THE NOTEBOOK</span>
            <h2>
              Latest dispatches<span className="article-total">06</span>
            </h2>
          </div>
          <span className="section-aside">
            Ideas worth a little of your time.
            <ArrowDown size={14} />
          </span>
        </div>
        <div className="article-toolbar">
          <div className="topic-tabs">
            {topics.slice(0, 5).map((t) => (
              <Button
                key={t}
                variant="ghost"
                size="sm"
                className={topic === t ? "topic-active" : ""}
                onClick={() => setTopic(t)}
              >
                {t}
              </Button>
            ))}
          </div>
          <div className="article-tools">
            <Button
              variant="ghost"
              size="icon"
              aria-label="Search articles"
              onClick={() => setSearchOpen((s) => !s)}
            >
              <Search />
            </Button>
            <label className="sort-select">
              <SlidersHorizontal size={15} />
              <select
                aria-label="Sort articles"
                value={sort}
                onChange={(e) => setSort(e.target.value)}
              >
                <option value="newest">Newest</option>
                <option value="popular">Most read</option>
              </select>
            </label>
          </div>
        </div>
        {searchOpen && (
          <input
            className="article-search"
            aria-label="Search article titles"
            placeholder="Search the dispatches…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        )}
        <ArticleGrid articles={sorted} />
        {sorted.length === 0 && (
          <div className="empty-state">No essays found. Try a different search.</div>
        )}
        <div className="endnote">
          <span />
          <span>You’re all caught up. Good things take time.</span>
          <span />
        </div>
      </section>
    </>
  );
}
