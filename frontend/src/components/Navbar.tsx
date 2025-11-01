"use client";
import { motion } from "framer-motion";

const Navbar = () => {
  return (
    <nav className="w-full backdrop-blur-lg bg-white/10 border-b border-white/20 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto flex justify-between items-center px-6 py-4">
        {/* Logo */}
        <motion.h1
          className="text-2xl font-extrabold tracking-tight text-white"
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          <span className="bg-gradient-to-r from-blue-400 via-purple-500 to-pink-500 bg-clip-text text-transparent">
            Karobar
          </span>{""}
          <span className="text-gray-900">AI</span>
        </motion.h1>
      </div>
    </nav>
  );
};

export default Navbar;
