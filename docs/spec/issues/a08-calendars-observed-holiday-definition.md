---
id: a08-calendars-observed-holiday-definition
spec_ids: [CAL-1, CAL-2, CAL-3]
kind: improvement
status: applied
---
## What the specification says

Section 7.1 names three calendars: `CD`, `BD-G` and `BD-P`. It does not say how a holiday that falls on a weekend is treated in each calendar.

## The problem

The holiday file has two dates for each holiday: the legal date and the observed date. When July 4 is a Saturday, the office is closed on Friday July 3. Regulation Z comment 2(a)(6)-2 says that a precise business day is every day except Sundays and legal public holidays. So the observed Friday is a precise business day. It is not a general business day.

## What this step did

- `BD-G`: not Saturday, not Sunday, not an observed holiday, not an office closure.
- `BD-P`: every day except Sundays and the legal holiday dates themselves. Saturdays count.
- Example: Christmas Day 2027 is a Saturday, observed on Friday 2027-12-24. The Friday is a `BD-P` day and not a `BD-G` day. The Saturday is neither: it is a legal holiday.

## Proposed change to the specification

Add this sentence to section 7.1: "A legal holiday that falls on a weekend is observed on the nearest weekday. The observed day is closed for BD-G. It is not a holiday for BD-P: BD-P excludes only Sundays and the legal holiday dates themselves."

## Resolution

Applied. Section 7.1 has the sentence, with the example of Christmas Day 2027 and the BD-G definition adopted for OI-04.
