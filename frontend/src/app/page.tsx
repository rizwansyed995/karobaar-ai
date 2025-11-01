'use client'
import React, { useState } from "react";
import ProductList from "../components/ProductList";
import CartProducts from "../components/CartProducts";
import { useCart } from "../context/CartContext";

export default function HomePage() {
  const [showCart, setShowCart] = useState(false);
  const { cart } = useCart();

  return (
    <main className="bg min-h-screen text-gray-900">
      
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-center mb-8 gap-4">
        <h1 className="text-4xl md:text-5xl font-extrabold">
          {showCart ? "Your Cart 🛒" : "Our Products 🛍️"}
        </h1>
        <button
          onClick={() => setShowCart(!showCart)}
          className="bg-blue-500 text-white px-5 py-3 rounded-lg shadow-lg hover:bg-blue-600 transition-all duration-300 transform hover:-translate-y-1"
        >
          {showCart ? "Back to Products" : `Go to Cart (${cart.length})`}
        </button>
      </div>

      {/* Content */}
      <div className="flex flex-col lg:flex-row gap-6">
        {/* Product Grid */}
        <div className={`grid grid-cols-1 gap-6 flex-1`}>
          {!showCart && <ProductList />}
        </div>

        {/* Sidebar Cart */}
        {showCart && (
          <div className="w-full bg-white p-6 rounded-2xl shadow-xl h-fit sticky top-6">
            <CartProducts />
          </div>
        )}
      </div>
    </main>
  );
}
