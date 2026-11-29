import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import { ArrowLeft, Clock } from "lucide-react";
import { featured, articles } from "@/lib/articles";
import { Button } from "@/components/ui/button";
import cover from "@/assets/release-gates.jpg";
export const Route = createFileRoute("/articles/$slug")({
  loader: ({ params }) => {
    const article = [featured, ...articles].find((a) => a.slug === params.slug);
    if (!article) throw notFound();
    return article;
  },
  head: ({ loaderData }) => ({
    meta: [
      { title: `${loaderData?.title ?? "Essay unavailable"} — The Dispatch` },
      {
        name: "description",
        content: loaderData?.excerpt ?? "Read independent engineering essays.",
      },
      { property: "og:title", content: loaderData?.title ?? "Essay unavailable — The Dispatch" },
      {
        property: "og:description",
        content: loaderData?.excerpt ?? "Independent engineering essays.",
      },
      { property: "og:type", content: "article" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ArticlePage,
});
function ArticlePage() {
  const article = Route.useLoaderData();
  return (
    <article className="reading-page">
      <Button asChild variant="ghost" className="back-link">
        <Link to="/">
          <ArrowLeft />
          All essays
        </Link>
      </Button>
      <div className="reading-header">
        <span className="category-label">{article.category}</span>
        <h1>{article.title}</h1>
        <p className="reading-deck">{article.excerpt}</p>
        <div className="author-line">
          <span className="avatar">{article.initials}</span>
          <div>
            <strong>{article.author}</strong>
            <span>
              {article.date}
              <i>·</i>
              <Clock size={12} />
              {article.readTime} min read
            </span>
          </div>
        </div>
      </div>
      <img
        className="reading-cover"
        src={cover}
        alt="Geometric release pipeline with an emerald quality gate"
      />
      <div className="article-prose">
        <p className="prose-lead">
          The best engineering teams don’t choose between moving quickly and building things that
          last. They build systems that make the two reinforce each other.
        </p>
        <p>
          It’s an appealing idea. In practice, however, the distance between a change that looks
          good in a pull request and a change that behaves well in production is where most of the
          interesting work happens. That distance deserves our attention.
        </p>
        <h2>Make the right thing the easy thing</h2>
        <p>
          Every team has a set of expectations: the tests should pass, the data should remain
          consistent, the interface should be accessible. When these expectations exist only as
          shared knowledge, they become easy to overlook under pressure.
        </p>
        <p>
          The answer isn’t another checklist in a document nobody opens. It’s a clear contract,
          embedded in the workflow, that gives people useful feedback at the moment they can act on
          it.
        </p>
        <blockquote>
          “Velocity isn’t how quickly you can ship a change. It’s how confidently you can ship the
          next one.”
        </blockquote>
        <h2>Start with a signal you can trust</h2>
        <p>
          Choose a small set of checks that reflect the outcomes you actually care about. A hundred
          passing checks mean very little if none of them catches the failure your customers
          experience.
        </p>
        <ul>
          <li>Define a baseline before making a change.</li>
          <li>Measure user outcomes, not just internal activity.</li>
          <li>Make failure actionable, with a clear path to recovery.</li>
          <li>Keep the feedback loop short enough to be useful.</li>
        </ul>
        <h2>Guardrails are a product decision</h2>
        <p>
          A conversion lift can hide a worse reading experience. A faster release can hide a loss of
          reliability. Pair your primary metric with a guardrail that protects the thing you refuse
          to compromise.
        </p>
        <p>
          On a small screen, a newsletter prompt that seems unobtrusive on desktop can cover the
          very essay someone came to read. The experiment may increase signups while quietly eroding
          trust. Good measurement makes that trade-off visible.
        </p>
        <h2>Build confidence, one release at a time</h2>
        <p>
          Start small. Automate one meaningful check. Learn from the failures it catches, and from
          the failures it misses. Over time, these quiet improvements compound into something much
          more valuable than a faster pipeline: a team that trusts its own work.
        </p>
        <div className="article-signoff">
          <span className="avatar">{article.initials}</span>
          <div>
            <strong>{article.author}</strong>
            <p>Writing about the craft of building better systems.</p>
          </div>
        </div>
      </div>
    </article>
  );
}
