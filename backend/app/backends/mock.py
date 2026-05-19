class MockBackend:
    EMBED_DIM = 1280

    async def embed(self, sequence: str) -> list[float]:
        return [0.0] * self.EMBED_DIM

    async def secondary_structure(self, sequence: str) -> str:
        return "C" * len(sequence)
