# E-commerce sales and inventory reconciliation

A refund can change a week that has already been reported. A missing channel can shift every following column. I built this offline example to show how to catch both problems before a sales team uses the numbers.

**Synthetic demonstration.** The pipeline reduced **1,707 inputs to 1,674 daily records**. Sales reconciled to the CNY across daily and weekly reports. Nine of 18 fictional styles had less than seven days of stock cover.

[Open the live review page](https://alex-qian-yzb.github.io/Ecommerce-Sales-Automation/) · [Inspect the Python pipeline](pipeline.py) · [See the audit](sample/audit.json) · [Download the inventory table](sample/inventory.csv)

![Reconciliation review with four weekly totals, exceptions and a low-cover queue.](figures/reconciliation.png)

## My role and the operating decision

During my merchandising internship I worked on sales reporting and automated updates to the input tables used by inventory trackers. I kept data writes separate from downstream formulas. This AI-assisted reconstruction uses a new local implementation with generated records. It writes CSVs and a browser snapshot. It has no workplace connectors, spreadsheets, screenshots or customer data.

## Where the numbers change

| Check | Demonstration result | Operational response |
|---|---:|---|
| Duplicate ticket and revision | 12 copies removed | Count one copy and halt on conflicting values. |
| Corrected sales | 18 older records replaced | Rebuild the affected week from the most recent revision. |
| Invalid rows | 3 rejected | Separate unknown channels, unknown styles and invalid values. |
| Sales reconciliation | CNY 0 difference | Check May daily totals and the four full weeks separately. |
| Stock available | 17,135 units | Keep 2,835 inbound units out of current availability. |

For example, ST-101 has 609 units available and sold 979 in seven days. That gives **4.35 days of cover**. Check the delivery date for its 268 inbound units before committing to a promotion. A seven-day threshold here is an illustrative rule.

## Reproduce or explore

Download the repository and open `index.html` in a browser. Use the stock filter to switch between all styles and the replenishment queue. The page reads a bundled local snapshot. To rebuild the sample, run Python 3.10 or later from this folder. No third-party libraries are required.

```bash
python pipeline.py
python -m unittest -v
```

The fixed seed regenerates the files in `sample/`. One local run took **0.014 seconds** for fixture generation, validation and export. That timing describes this small simulated run only. Five tests cover revision order, missing channels, inventory joins, equal-revision conflicts and repeatable refreshes.

- [Style-day ledger](sample/sales.csv) uses channel, date and style as the final grain. Monetary values are whole CNY.
- [Daily totals](sample/daily.csv) cover May 1–31. [Weekly totals](sample/weeks.csv) cover four complete ISO weeks, May 4–31. The fixed channel order is Tmall, Douyin and JD.
- [Stock table](sample/inventory.csv) joins three simulated inputs. Available units equal store plus warehouse stock. Cover divides this by recent daily sales. Zero demand leaves cover undefined.
- [Browser snapshot](sample/snapshot.js) also powers the standalone BI dashboard. Its data are identical in both repositories. Regenerating one local copy does not update the other automatically.

**Credits.** Workflow design by Zhixuan Qian. The simulation is an independent portfolio implementation. All names, prices, dates, quantities and exceptions in the demo are fictional.
