# Campus Crunch — Editable draw.io UML Diagrams

These diagrams are native, editable draw.io files. They are not embedded
pictures: every activity, decision, lifeline, activation, frame and connector
can be moved or edited in diagrams.net.

## Open in diagrams.net

1. Go to **https://app.diagrams.net**.
2. Choose **File → Open from Device** (or **Open Existing Diagram**).
3. Select `Campus_Crunch_UML.drawio`.
4. Use the page tabs at the bottom to switch between the seven diagrams.

The same seven pages are also available as standalone files inside
`individual/`, so any one diagram can be imported on its own.

The final 2× PNG exports are inside `exports/`. These are the images used in
the final report and in the slide figures:
`AD-01.png` through `SD-03.png`.

## Page index

| Page | Diagram | Type | Standalone file |
|---|---|---|---|
| AD-01 | Customer Places an Order and Completes Simulated Payment | Activity | `individual/AD-01.drawio` |
| AD-02 | Staff Processes, Advances and Cancels Orders | Activity | `individual/AD-02.drawio` |
| AD-03 | Admin Adds or Edits a Menu Item | Activity | `individual/AD-03.drawio` |
| AD-04 | Customer Cancels a Received Order | Activity | `individual/AD-04.drawio` |
| SD-01 | Customer Checkout and Simulated Payment | Sequence | `individual/SD-01.drawio` |
| SD-02 | Staff Advances an Order while the Customer Tracks It Live | Sequence | `individual/SD-02.drawio` |
| SD-03 | Admin Menu Management and Availability Toggle | Sequence | `individual/SD-03.drawio` |

## Editing notes

- Activity diagrams use swimlane backgrounds, rounded activity boxes,
  decision diamonds, start/end nodes and labelled alternative paths.
- Sequence diagrams use participant headers, lifelines, activation bars,
  labelled messages and `alt` / `opt` / `loop` frames.
- Colours follow the Campus Crunch palette: orange `#F25C05`, dark ink
  `#111827`, cream page background `#FAFAF8`, and pale activity fills.
- The original source text and detailed descriptions are in the final
  report and in the archived PlantUML pack (`uml_diagrams`) inside the
  Desktop `switch  the files` folder.

## Exporting from diagrams.net

Use **File → Export…** and choose **PNG** or **PDF**. For a report or slide,
export at 2× or 3× scale. The final PNG exports in this pack were produced at
2× resolution and use the cream page background.
