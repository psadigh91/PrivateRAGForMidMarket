export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-4">
      <div className="w-full max-w-md">
        {/* Logo/Brand */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-white mb-2">
            🔐 Private RAG
          </h1>
          <p className="text-slate-300">
            Secure document intelligence
          </p>
        </div>

        {/* Auth Card */}
        <div className="bg-white rounded-lg shadow-2xl p-8">
          {children}
        </div>

        {/* Footer */}
        <div className="text-center mt-6 text-sm text-slate-300">
          <p>
            Powered by AWS • Private • Secure
          </p>
        </div>
      </div>
    </div>
  );
}
