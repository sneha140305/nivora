import "./CompatibilityInsights.css";

const insights = {
  sleep: {
    title: "Sleep Schedule",
    strength: "Your sleep and wake schedules are well aligned.",
    discussion: "Discuss quiet hours, bedtime routines, and morning activities.",
    suggestion: "Agree on quiet hours so both roommates can maintain a comfortable routine.",
  },
  cleanliness: {
    title: "Cleanliness",
    strength: "You have similar expectations about keeping your space clean.",
    discussion: "Discuss cleaning responsibilities and how frequently shared spaces should be cleaned.",
    suggestion: "Create a simple weekly cleaning schedule for shared areas.",
  },
  noise: {
    title: "Noise Tolerance",
    strength: "Your preferences around noise levels are compatible.",
    discussion: "Discuss music, calls, entertainment, and quiet hours.",
    suggestion: "Agree on quiet hours and use headphones when needed.",
  },
  budget: {
    title: "Budget",
    strength: "Your accommodation budgets are compatible.",
    discussion: "Discuss rent, utilities, groceries, deposits, and shared expenses.",
    suggestion: "Keep a shared expense record and agree on how bills will be divided.",
  },
  work_schedule: {
    title: "Work Schedule",
    strength: "Your daily work or study routines are compatible.",
    discussion: "Discuss work-from-home needs, study hours, and different daily routines.",
    suggestion: "Coordinate shared-space usage around important work and study hours.",
  },
  social: {
    title: "Social Lifestyle",
    strength: "Your social preferences are well aligned.",
    discussion: "Discuss personal space, social activities, and how much interaction you prefer.",
    suggestion: "Respect each other's need for personal time and social interaction.",
  },
  guests: {
    title: "Guest Frequency",
    strength: "You have similar expectations about having guests.",
    discussion: "Discuss guest permissions, overnight stays, and advance notice.",
    suggestion: "Set clear guest guidelines that feel comfortable for both roommates.",
  },
  food: {
    title: "Food Preference",
    strength: "Your food preferences are compatible.",
    discussion: "Discuss kitchen arrangements, groceries, and food storage.",
    suggestion: "Agree on shared kitchen rules and food-storage arrangements.",
  },
  pets: {
    title: "Pet Preference",
    strength: "Your pet preferences are compatible.",
    discussion: "Discuss pet permissions, responsibilities, and allergies or restrictions.",
    suggestion: "Clarify pet-related responsibilities and house rules before moving in.",
  },
};

function CompatibilityInsights({
  categoryScores = {},
  conflictFactors = [],
}) {
  const scoredCategories = Object.entries(categoryScores).filter(
    ([, score]) => score !== null && score !== undefined
  );

  const strongMatches = scoredCategories.filter(([, score]) => score >= 80);
  const areasToDiscuss = scoredCategories.filter(([, score]) => score < 50);
  const moderateMatches = scoredCategories.filter(
    ([, score]) => score >= 50 && score < 80
  );

  const discussionCategories = new Set([
    ...conflictFactors,
    ...areasToDiscuss.map(([category]) => category),
  ]);

  const alignmentCategories = moderateMatches
    .map(([category]) => category)
    .filter((category) => !discussionCategories.has(category));

  const getInsight = (category) => insights[category];

  return (
    <section className="compatibility-insights">
      <div className="insights-heading">
        <p className="discover-eyebrow">SMART MATCH ANALYSIS</p>
        <h2>Your Co-living Insights</h2>
        <p>
          Understand your shared lifestyle preferences and identify things
          worth discussing before becoming roommates.
        </p>
      </div>

      {scoredCategories.length === 0 ? (
        <div className="insights-empty">
          Not enough lifestyle information is available to generate insights.
        </div>
      ) : (
        <>
          <div className="insights-summary">
            <div className="insights-summary-card">
              <span className="insights-summary-number">
                {strongMatches.length}
              </span>
              <span>Strong matches</span>
            </div>

            <div className="insights-summary-card">
              <span className="insights-summary-number">
                {moderateMatches.length}
              </span>
              <span>Areas to align</span>
            </div>

            <div className="insights-summary-card">
              <span className="insights-summary-number">
                {discussionCategories.size}
              </span>
              <span>Topics to discuss</span>
            </div>
          </div>

          {strongMatches.length > 0 && (
            <div className="insights-group">
              <h3>
                <span className="insights-icon">✓</span>
                Your lifestyle strengths
              </h3>

              <div className="insights-cards">
                {strongMatches.map(([category, score]) => {
                  const insight = getInsight(category);
                  if (!insight) return null;

                  return (
                    <article className="insight-card strength-card" key={category}>
                      <div className="insight-card-top">
                        <h4>{insight.title}</h4>
                        <span className="insight-score">{Math.round(score)}%</span>
                      </div>
                      <p>{insight.strength}</p>
                    </article>
                  );
                })}
              </div>
            </div>
          )}

          {alignmentCategories.length > 0 && (
            <div className="insights-group">
              <h3>
                <span className="insights-icon alignment-icon">↔</span>
                Areas where you can align
              </h3>

              <div className="insights-cards">
                {alignmentCategories.map((category) => {
                  const insight = getInsight(category);
                  const score = categoryScores[category];

                  if (!insight) return null;

                  return (
                    <article className="insight-card alignment-card" key={category}>
                      <div className="insight-card-top">
                        <h4>{insight.title}</h4>
                        <span className="insight-score">
                          {Math.round(score)}%
                        </span>
                      </div>
                      <p>{insight.discussion}</p>
                      <div className="insight-suggestion">
                        <strong>Suggestion:</strong> {insight.suggestion}
                      </div>
                    </article>
                  );
                })}
              </div>
            </div>
          )}

          {discussionCategories.size > 0 && (
            <div className="insights-group">
              <h3>
                <span className="insights-icon discussion-icon">!</span>
                Worth discussing before moving in
              </h3>

              <div className="insights-cards">
                {[...discussionCategories].map((category) => {
                  const insight = getInsight(category);
                  const score = categoryScores[category];

                  if (!insight) return null;

                  return (
                    <article className="insight-card discussion-card" key={category}>
                      <div className="insight-card-top">
                        <h4>{insight.title}</h4>
                        {score !== null && score !== undefined && (
                          <span className="insight-score">
                            {Math.round(score)}%
                          </span>
                        )}
                      </div>
                      <p>{insight.discussion}</p>
                      <div className="insight-suggestion">
                        <strong>Suggestion:</strong> {insight.suggestion}
                      </div>
                    </article>
                  );
                })}
              </div>
            </div>
          )}

          <div className="insights-note">
            These insights are based on the available lifestyle compatibility
            scores. A difference does not automatically mean you would be
            incompatible roommates. Honest communication can help establish
            comfortable shared expectations.
          </div>
        </>
      )}
    </section>
  );
}

export default CompatibilityInsights;