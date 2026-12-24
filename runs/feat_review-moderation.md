# feat(reviews): add customer review flagging and admin hidden review moderation

This branch introduces a review moderation workflow allowing customers to flag inappropriate reviews and admins to review hidden ones. Reviews automatically become hidden once they receive three flags. A database migration adds the review_flags table and review status column.

## Changes
- Added a ReviewFlag model and review status column via Alembic migration 0004.
- Added POST /reviews/<id>/fn for customers to flag reviews (with reason validation, self-flag check, and duplicate flag prevention).
- Added GET /reviews/hidden endpoint for admins to list hidden reviews.
- Updated public review queries and rating summaries to exclude hidden reviews.

## Functions
- `shoplite/api/reviews.py::flag_review` (implemented): Flags a review by ID with a given reason and returns its updated status and flag count.
- `shoplite/api/reviews.py::list_hidden_reviews` (implemented): Lists paginated reviews hidden by flags for authenticated administrators.
- `shoplite/services/reviews.py::review_query` (implemented): Returns a database query for published reviews of a product ordered by newest first.
- `shoplite/services/reviews.py::rating_summary` (implemented): Calculates the average rating and review count for published reviews of a product.
- `shoplite/services/reviews.py::flag_review` (implemented): Records a user flag on a review and hides the review if the total flags reach the threshold.
- `shoplite/services/reviews.py::hidden_review_query` (implemented): Returns a database query for hidden reviews ordered by ID.
- `shoplite/services/reviews.py::score_review_text` (empty): Placeholder function for scoring review text using a moderation model.

## Could not determine
- Nothing.

## Release note
Customers can flag reviews (POST /reviews/<id>/flag). Three flags hide a review; admins list hidden reviews at GET /reviews/hidden.
