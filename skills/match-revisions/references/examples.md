# Examples

For requests `["kit@2","box@3"]` and offers `["box@3","kit@1"]`, return `{"found":["box@3"],"missing":["kit@2"]}`.

For requests `["kit@2"]` and no offers, return `{"found":[],"missing":["kit@2"]}`.
