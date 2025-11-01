export async function fetchProducts(): Promise<any[]> {
  try {
    const res = await fetch("http://127.0.0.1:8000/api/products");
    if (!res.ok) {
      console.error("Failed to fetch products:", res.statusText);
      return [];
    }
    const data = await res.json();
    // Ensure we return an array (your FastAPI returns [] or dict if not found)
    return Array.isArray(data) ? data : [];
  } catch (err) {
    console.error("Error fetching products:", err);
    return [];
  }
}
