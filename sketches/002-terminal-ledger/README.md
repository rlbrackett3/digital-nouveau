## Variant: Terminal Ledger
### Design stance
The library as command line — the reading log is the artifact, dot-leader index, zero chrome.
### Key choices
- Layout: single 760px column, chronological `lib.log` rows with dot leaders; entry = man page (NAME/META/TAGS/CROSS-REFERENCES)
- Typography: Courier only, 13px, monospace discipline end to end
- Color: DN cyan/red on black, no images in the index — text IS the interface
- Interaction: `lib --grep>` filter prompt, entry via click, `q` returns; vault file path shown per entry (traceability)
### Trade-offs
- Strong at: density (85 books scan in 2 screens), on-brand for the cyan-terminal identity, zero image payload
- Weak at: no visual warmth, covers hidden, less inviting to non-readers
### Best for
- The archive purist view; could coexist as /skyfi/lib with grid as /skyfi/books
