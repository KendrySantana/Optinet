module.exports = {
  transpileDependencies: [
    'vuetify',
    'vue-echarts',
    'resize-detector'
  ],

  configureWebpack: {
    devtool: 'source-map'
  },

  publicPath: '/',
  outputDir: 'dist',
  assetsDir: '',

  devServer: {
  proxy: {
    '^/api': { target: 'http://localhost:8000', changeOrigin: true },
    '^/admin': { target: 'http://localhost:8000', changeOrigin: true },
    '^/static': { target: 'http://localhost:8000', changeOrigin: true },
    '^/tiles': { target: 'http://localhost:8000', changeOrigin: true }
    },
  historyApiFallback: true
  }
}
