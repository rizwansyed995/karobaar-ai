'use client'
import React from "react";

interface ProductCardProps {
  id: number;
  name: string;
  list_price: number;
  qty_available: number;
  image_url?: string | null;
  onAddToCart: (product: { id: number; name: string; list_price: number }) => void;
}

const ProductCard: React.FC<ProductCardProps> = ({ id, name, list_price, qty_available, image_url, onAddToCart }) => {
  return (
    <div
  className="group border border-gray-200 bg-white rounded-2xl p-4 shadow-sm hover:shadow-2xl transition-all duration-300 flex flex-col  hover:-translate-y-1"
>
  {image_url && (
    <div className="relative mb-3">
      <img
        src={image_url}
        alt={name}
        className="w-full h-52 object-cover rounded-xl"
      />
      {qty_available === 0 && (
        <div className="absolute inset-0 bg-black/50 flex items-center justify-center rounded-xl">
          <p className="text-white font-semibold text-lg">Out of Stock</p>
        </div>
      )}
    </div>
  )}

  <div className="flex flex-col flex-grow">
    <h2 className="font-semibold text-xl text-gray-900 group-hover:text-blue-600 transition-colors">
      {name}
    </h2>
    <p className="mt-2 text-gray-600">Price: <span className="font-medium text-gray-900">₹{list_price}</span></p>
    <p className="mt-1 text-gray-500 text-sm">
      {qty_available > 0 ? `${qty_available} in stock` : "Unavailable"}
    </p>

    <button
      onClick={() => onAddToCart({ id, name, list_price })}
      disabled={qty_available === 0}
      className={`mt-4 py-2.5 px-4 rounded-lg text-white font-semibold transition-all duration-300 ${
        qty_available === 0
          ? "bg-gray-600 cursor-not-allowed"
          : "bg-blue-500 hover:bg-blue-600 active:scale-95 shadow-md hover:shadow-lg cursor-pointer"
      }`}
    >
      {qty_available === 0 ? "Out of Stock" : "Add to Cart"}
    </button>
  </div>
</div>

  );
};

export default ProductCard;
