# Tag Categories — Plan

core.TagCategory model with a unique name and JSON form identifiers;
an empty list represents all forms. Optional FK on Tag uses SET_NULL. Additive migration.
The Django form validates choices and reuses the Ninja form projection.
The projection filters suggestions by form model; the eligibility rule is
transport-independent. Suggestions gain optional category fields.
The frontend reuses CRUD, navigation and a new multiple-choice component; TagPicker
groups suggestions without hiding selected tags. The Django catalog translates text.

Test rules/forms with mocked ORM, the Vue component with controlled callbacks,
and actual CRUD, permissions and deletion integration. Measure unit coverage separately.
