"""
Usage: python cli.py your_resume.pdf ["target role"]
"""
import sys
from pdf_reader import extract_resume_text
from agent import review_resume, ResumeReview


def print_review(review: ResumeReview):
    print("\n" + "=" * 60)
    print(f"OVERALL SCORE: {review.overall_score}/10")
    print("=" * 60)
    print(f"\n{review.role_fit_summary}\n")

    print("--- Category Scores ---")
    for category, score in review.category_scores.model_dump().items():
        label = category.replace("_", " ").title()
        print(f"  {label}: {score}/10")

    print("\n--- Top Strengths ---")
    for s in review.top_strengths:
        print(f"  + {s}")

    print("\n--- Critical Issues ---")
    for i in review.critical_issues:
        print(f"  ! {i}")

    if review.bullet_rewrites:
        print("\n--- Bullet Rewrites ---")
        for b in review.bullet_rewrites:
            print(f"\n  Original: {b.original}")
            print(f"  Issue: {b.issue}")
            print(f"  Rewrite: {b.suggested_rewrite}")

    print("\n--- Missing Keywords ---")
    print("  " + ", ".join(review.missing_keywords))

    print("\n--- Recommended Next Steps ---")
    for i, step in enumerate(review.recommended_next_steps, 1):
        print(f"  {i}. {step}")
    print()


def main():
    if len(sys.argv) < 2:
        print("Usage: python cli.py <resume.pdf> [\"target role\"]")
        sys.exit(1)

    pdf_path = sys.argv[1]

    if len(sys.argv) >= 3:
        target_role = sys.argv[2]
    else:
        target_role = input("What role are you applying for? ").strip()

    print(f"\nReading {pdf_path}...")
    resume_text = extract_resume_text(pdf_path)

    print(f"Analyzing against: {target_role}...")
    review = review_resume(resume_text, target_role)
    if review is None:
        raise SystemExit("The model did not return a review. Try again.")

    print_review(review)


if __name__ == "__main__":
    main()
