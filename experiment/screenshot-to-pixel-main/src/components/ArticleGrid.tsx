import { useState } from "react";
import { Link } from "@tanstack/react-router";
import { Bookmark, Eye, ArrowUpRight } from "lucide-react";
import { Button } from "./ui/button";
import type { Article } from "@/lib/types";
import artwork from "@/assets/engineering-essays.jpg";
export function ArticleGrid({ articles }: { articles: Article[] }) {
  const [saved, setSaved] = useState<string[]>([]);
  return (
    <div className="article-grid">
      {articles.map((article) => (
        <article className="essay-card" key={article.slug}>
          <Link
            to="/articles/$slug"
            params={{ slug: article.slug }}
            className={`essay-art art-${article.artwork}`}
          >
            <img src={artwork} alt={`${article.category} geometric editorial illustration`} />
            <span className="art-arrow">
              <ArrowUpRight size={18} />
            </span>
          </Link>
          <div className="essay-category">
            <span>{article.category}</span>
            <span>{article.readTime} min read</span>
          </div>
          <Link to="/articles/$slug" params={{ slug: article.slug }}>
            <h3>{article.title}</h3>
          </Link>
          <p>{article.excerpt}</p>
          <div className="essay-meta">
            <span>{article.date}</span>
            <span className="view-count">
              <Eye size={13} />
              {article.views}
            </span>
            <Button
              variant="ghost"
              size="icon"
              title={saved.includes(article.slug) ? "Remove bookmark" : "Bookmark article"}
              aria-label={`${saved.includes(article.slug) ? "Remove bookmark for" : "Bookmark"} ${article.title}`}
              aria-pressed={saved.includes(article.slug)}
              onClick={() =>
                setSaved((s) =>
                  s.includes(article.slug)
                    ? s.filter((x) => x !== article.slug)
                    : [...s, article.slug],
                )
              }
            >
              <Bookmark className={saved.includes(article.slug) ? "bookmark-saved" : ""} />
            </Button>
          </div>
        </article>
      ))}
    </div>
  );
}
