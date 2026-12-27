# Stage 10. Open files from strangers

| Branch | Time | Files | Tests |
| --- | --- | --- | --- |
| `10-photos` | 2.5 h | `inbox.py` | `tests/test_10_files.py` |

**At the end you have:** PDFs and photos become text, opened only inside the sandbox and read only once.

## The plan

Start Claude in plan mode and type `/stage 10`.

**A good plan has:**

- Why a photo is untrusted, before how to read it
- The size of photo you will try, and how you will compare
- What the person sees when a bill came from a photo

**Say no if:**

- It opens the file with Pillow or pypdf outside the sandbox
- It adds a second AI model just for photos

## Build

**Idea:** real bills are paper. But a PDF or photo is a file made by a stranger, and programs that open files have holes. So open them in the same sandbox.

**Write** `read_text` in `inbox.py`, and the Pillow code in `CLEAN_PHOTO`. It runs inside the sandbox and should:

1. Read the photo from `sys.stdin.buffer`.
2. Turn it the right way up with `ImageOps.exif_transpose`, and make it RGB.
3. Shrink it to fit 1000 x 1400 with `thumbnail`.
4. Paste it into a new, empty image, so hidden details such as the shop's location are gone.
5. Write a JPEG to `sys.stdout.buffer`.

**Try a real one:** copy a practice bill by hand onto paper, photograph it, and give the photo to `offgrid watch`. The first photo can take several minutes on your laptop.

- **Why shrink it:** a big photo becomes thousands of tokens. Too small, and an 8 looks like a 3. Try three sizes and write down what happens.
- **What protects you from misreading:** the sums. If a digit is wrong, the lines rarely add up. The screen also tells the person to compare with the paper.
- **The alternative:** an OCR program such as Tesseract. Faster, and weaker on handwriting.

## Done when

- [ ] All 5 tests pass
- [ ] A bill written by hand went through from photo to problem

## Interview questions

1. How can a photo attack you?
2. What happens when a digit is misread?
3. When would OCR be better?
