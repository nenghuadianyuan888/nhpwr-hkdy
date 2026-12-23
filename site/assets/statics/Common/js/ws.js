if (!(/msie [6|7|8|9]/i.test(navigator.userAgent))){new WOW().init();}

$(function(){
    $('.banner .owl-carousel').owlCarousel({
      loop:true,
      items:1,
      margin:0,
      smartSpeed:450,
      autoplay:true,
      autoplayTimeout:5000,
      autoplayHoverPause:false,
      
  });

    $('.nav > div').hover(function(event) {
        $(this).find('.son').slideDown()
    },function(){
        $(this).find('.son').slideUp()
    });
})

