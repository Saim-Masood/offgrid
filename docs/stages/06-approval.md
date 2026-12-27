# Stage 6. A person decides

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `06-approval` | 1.5 h | `approval.py` | `tests/test_06_approval.py` |

**At the end you have:** Nothing reaches the supplier's letter unless a person approved exactly what they saw.

## The plan

Start Claude in plan mode and type `/stage 6`.

**A good plan has:**

- The attack: a finding changes between looking and pressing y
- Where the digest is made and where it is compared
- Everything in one transaction

**Say no if:**

- It adds an approve tool for the model
- It adds an "approve all" option

## Build

**Idea:** accusing a supplier can end a friendship. A person decides, not a program.

**Write** `digest`, `waiting`, `decide` and `report` in `approval.py`. `watch` has already stored the problems it found, so you can now judge them:

```powershell
uv run offgrid review
```

- **Why the digest:** you look at "should be Rs 800". Before you press y, something changes it to 8. Without the fingerprint, you have approved words you never saw.
- **Why there is no approve tool:** the model cannot misuse what it does not have. That beats telling it not to.
- **The alternative:** approve everything automatically above some confidence. **Reasonable** for small amounts, once you have months of evidence.

## Done when

- [ ] All 7 tests pass
- [ ] You approved one finding and rejected one with `offgrid review`

## Interview questions

1. What does the digest protect against?
2. Why does the model have no approve tool?
3. When would automatic approval be reasonable?
