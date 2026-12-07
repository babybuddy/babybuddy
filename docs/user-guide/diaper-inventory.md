# Diaper inventory

Open **Activities → Diaper Changes** and expand **Diaper size and alerts**.
Choose the child's current size and the number of days of advance notice you want
(default: three). The same preferences and size history are available from the
child's profile in the new web interface.

In **Stock by size**, choose a size and add the quantity purchased. You can keep
several sizes at once. To reconcile an incorrect count, choose **Correct stock
total**, enter the actual quantity and provide a reason.

Once tracking is enabled, recording a diaper change removes one diaper. Editing
that record does not remove another. Deleting it restores its original size, even
when the child has since moved to another size. Existing historical records and
entries dated before tracking started do not change the starting stock. Recording
care remains possible when stock runs out; a negative book balance indicates that
the stock count needs correction.

The summary shows the current size, available quantity, daily average, estimated
duration and depletion date. Only the current size contributes to the forecast.
Unavailable estimates appear as a dash. Size identifiers are stable across
languages. The initial catalog uses Brazilian labels; other regions fall back to
that catalog rather than assume a universal manufacturer equivalence.

A low-stock alert remains active until sufficient stock of the current size is
added or corrected. Adding another size does not dismiss it. Changing the child's
size evaluates the newly selected size. Empty stock also generates an alert.

Enable **Device notifications** to receive Web Push. The server needs its existing
Web Push keys and the `process_countdowns` worker. Android uses its existing
notification permission, notification history and **Today → Alerts**. Android
checks the server periodically even without a home widget; background delivery
can be delayed by the operating system. New server and Android versions are both
required. Stock calculations remain on the server.

Deployment requires core migrations 0058–0059 and notifications migration 0002.
Back up the database before upgrading. No historical stock is created or inferred
by these migrations.

## Brand weight ranges

Open the child's profile and choose **Edit → Diaper weight limits → Use my
brand's ranges**. Optionally enter a brand/model and copy the minimum and maximum
weights from the package for each size. Values are in kilograms; leave a bound
blank when the package does not specify it. Save the profile to apply the ranges
only to that child.

The size-change estimate uses the configured upper weight limit. These are
commercial size references, not clinical growth targets. To remove your custom
ranges, select **Use default ranges** and save. The original average ranges are
restored. Stock quantities and recorded measurements are unchanged.
