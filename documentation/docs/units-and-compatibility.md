# Units and compatibility

## Supported units

| Quantity                      | Input/display     | Canonical storage |
| ----------------------------- | ----------------- | ----------------- |
| Body weight                   | kg, g, lb         | kg                |
| Height and head circumference | cm, in            | cm                |
| Temperature                   | °C, °F, K         | K                 |
| Feeding/food volume           | mL, L, fl oz (US) | L                 |
| Feeding/food weight           | g, kg, oz         | g                 |

A 120 mL feeding is stored as 0.12 L. A 37 °C temperature is stored as 310.15 K.
Display preferences convert the same quantity; they do not change the event.
Weight and volume are never added together as one food total. Fluid ounces
mean US fluid ounces, not Imperial fluid ounces, and are different from weight
ounces. Teaspoons, tablespoons and mass-to-volume conversion are not supported
by this conversion layer.

## Existing data

Old values without a unit remain unspecified rather than being silently
reinterpreted. Unknown feeding quantities remain in separate chart groups;
food totals exclude them. Growth calculations require valid, known units.

The explicit growth/temperature conversion command can preview changes and
requires a backup snapshot when applying them. It is not a universal converter
for feeding, pumping or medication data. Review source units before applying a
conversion. Editing an unknown-unit growth record also needs attention: the
current form's kg/cm/°C fallback is not proof of the original unit.

## Integration differences

| Consumer                   | Contract / limitation                                                                                                                                                      |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Legacy measurement `/api/` | Weight is kg, length cm and temperature °C on input/output, regardless of profile preference. Clients must convert other units before sending.                             |
| Legacy feeding `/api/`     | `amount_kind=volume` means litres; `weight` means grams. The serializer does not apply display-unit conversion. Clients assuming all amounts are mL or oz need adaptation. |
| New feeding forms          | Formula/fortified milk use volume. Direct breastfeeding clears numeric amounts and keeps duration/side. Type/method combinations are validated.                            |
| Pumping                    | Side amounts retain the total's existing semantics; feeding's litre conversion must not be assumed.                                                                        |
| Medication                 | Dosage units have their own contract; feeding conversion does not normalize drug doses.                                                                                    |
| Flutter app                | Requires this fork's `/api/v2/`. The upstream legacy API alone is insufficient.                                                                                            |
| Old Play Store app         | Separate application; automatic import of its local data is not established.                                                                                               |
| Database downgrade         | SQLite/PostgreSQL support does not make the new schema interchangeable with older/upstream releases. An image rollback is not a verified data downgrade.                   |

The server's 3.0 version does not rename the API to `/api/v3/`. Keeping a route
does not guarantee unchanged semantics for every third-party integration.
The stored canonical unit is not necessarily the unit originally typed.
