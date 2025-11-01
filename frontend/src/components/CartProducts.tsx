"use client";
import React, { useState } from "react";
import { useCart } from "../context/CartContext";

const WHATSAPP_TOKEN = "EAAKO5six6O8BPoh05BPA1kTdfD7SgaNkJT3NuBEdpT9O4mHYf35NEBhtDNI4BZB3ZBsRANhwi9ZCIDtitjjVIru4m6DtGsmKnCwtko9ZBmvcDfCyRvQ773RbrQx1OtzkmrrnnxQmZCRsLlLUulwz2QlBoFyJ489K8WZCxVdKvPBWbpYeUzGJHMZCDedvTEd6hGmbZBU2MDvMMTArsBYh4OWpXwJPVaZCuz5Hq6LZBs";
const PHONE_NUMBER = "918247548949";

const CartProducts: React.FC = () => {
  const { cart, removeFromCart, clearCart } = useCart();
  const [loading, setLoading] = useState(false);
  const [showPaymentOptions, setShowPaymentOptions] = useState(false);

  const total = cart.reduce((sum, item) => sum + item.list_price * item.quantity, 0);

  if (cart.length === 0) return <p>Your cart is empty.</p>;

  const handleBuyNow = async (paymentMethod: string) => {
    setLoading(true);
    setShowPaymentOptions(false);

    try {
      for (const item of cart) {
        const body = {
          messaging_product: "whatsapp",
          to: PHONE_NUMBER,
          text: {
            body: `✅ Order confirmed!\n\nProduct: ${item.name}\nQty: ${item.quantity}\nPayment Method: ${paymentMethod}\nTotal: ₹${(
              item.list_price * item.quantity
            ).toFixed(2)}`
          },
        };

        const res = await fetch("https://graph.facebook.com/v22.0/703129166223867/messages", {
          method: "POST",
          headers: {
            Authorization: `Bearer ${WHATSAPP_TOKEN}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
        });

        if (!res.ok) {
          const data = await res.json();
          throw new Error(JSON.stringify(data));
        }
      }

      clearCart();
      alert("Order placed successfully via WhatsApp!");
    } catch (err: any) {
      console.error(err);
      alert(`Error sending WhatsApp message: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Cart Items */}
      {cart.map((item) => (
        <div
          key={item.id}
          className="flex justify-between items-center border p-4 rounded bg-white shadow hover:shadow-md transition"
        >
          <div className="flex items-center gap-4">
            {item.image_url && (
              <img
                src={item.image_url}
                alt={item.name}
                className="w-20 h-20 object-cover rounded"
              />
            )}
            <div>
              <p className="font-bold text-lg">{item.name}</p>
              <p className="text-sm text-gray-500">Qty: {item.quantity}</p>
            </div>
          </div>
          <div className="flex gap-4 items-center">
            <p className="font-semibold text-gray-700">
              ₹{(item.list_price * item.quantity).toFixed(2)}
            </p>
            <button
              onClick={() => removeFromCart(item.id)}
              className="text-red-500 hover:underline text-sm"
            >
              Remove
            </button>
          </div>
        </div>
      ))}

      {/* Total */}
      <p className="mt-4 font-bold text-xl text-right">
        Total: ₹{total.toFixed(2)}
      </p>

      {/* Action Buttons */}
      <div className="flex gap-4 mt-4 justify-end">
        <button
          onClick={clearCart}
          className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600 transition"
        >
          Clear Cart
        </button>

        <button
          onClick={() => setShowPaymentOptions(true)}
          disabled={loading}
          className="bg-green-500 text-white px-4 py-2 rounded hover:bg-green-600 disabled:bg-gray-400 transition"
        >
          {loading ? "Processing..." : "Buy Now"}
        </button>
      </div>

      {/* Payment Options Modal */}
      {showPaymentOptions && (
        <div className="fixed inset-0 bg-black bg-opacity-40 flex justify-center items-center z-50">
          <div className="bg-white p-6 rounded-lg shadow-lg w-80 text-center">
            <h2 className="text-lg font-semibold mb-4">Select Payment Method</h2>
            <div className="space-y-3">
              {["UPI", "Credit/Debit Card", "Cash on Delivery"].map((method) => (
                <button
                  key={method}
                  onClick={() => handleBuyNow(method)}
                  className="w-full bg-blue-500 text-white py-2 rounded hover:bg-blue-600 transition"
                >
                  {method}
                </button>
              ))}
            </div>
            <button
              onClick={() => setShowPaymentOptions(false)}
              className="mt-4 text-gray-600 hover:underline text-sm"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default CartProducts;
