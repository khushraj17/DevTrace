const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export async function ingestRepository(githubUrl) {
  const response = await fetch(
    `${API_BASE_URL}/repositories/ingest`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        github_url: githubUrl,
      }),
    }
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail || "Repository ingestion failed."
    );
  }

  return data;
}

export async function sendChatMessage(repositoryId, message) {
  const response = await fetch(
    `${API_BASE_URL}/repositories/${repositoryId}/chat`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message }),
    }
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail || "Failed to get an answer."
    );
  }

  return data;
}